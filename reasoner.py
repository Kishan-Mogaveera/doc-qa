"""Question processing + reasoning: rule-based question typing, forward chaining
(transitive is_a / located_in / causes), property inheritance, heuristic search."""
import re, math
from kb import keys, clean

def sim(a, b):
    A, B = set(keys(a)), set(keys(b))
    return len(A & B) / len(A | B) if A and B else 0.0

def subset(a, b):
    A, B = set(keys(a)), set(keys(b))
    return bool(A) and A <= B

def find(kb, ent, rels, thr=0.5):            # facts whose SUBJECT matches ent
    return [f for f in kb.facts if f['r'] in rels and (sim(ent, f['s']) >= thr or subset(f['s'], ent))]

def chain(kb, ent, rel):
    """Forward chaining (BFS): transitive closure of `rel` from ent -> [(node, path)]."""
    out, seen, queue = [], set(), [(ent, [])]
    while queue:
        e, path = queue.pop(0)
        for f in find(kb, e, [rel]):
            if f['o'] in seen: continue
            seen.add(f['o']); p = path + [f]
            out.append((f['o'], p)); queue.append((f['o'], p))
    return out

T = lambda f: f"({f['s']}) --{f['r']}--> ({f['o']})"
art = lambda w: 'an' if w[:1].lower() in 'aeiou' else 'a'

def mk(kb, answer, facts, trace, rule, conf=1.0):
    sids = sorted({f['sid'] for f in facts})
    return dict(answer=answer, rule=rule, confidence=round(conf, 2), trace=trace,
                evidence=[kb.sentences[i] for i in sids])

# ---------- rule handlers (return None when KB has no support) ----------
def isa_yn(kb, ent, target):
    tr = [f"Goal: derive IS-A({ent}, {target}) by forward chaining over is_a facts"]
    for o, path in chain(kb, ent, 'is_a'):
        if subset(target, o):
            return mk(kb, f"Yes. {path[0]['s']} is {art(o)} {o}.", path, tr + [T(f) for f in path] + ["Goal derived"], 'yes/no + inference')
    return mk(kb, "No - this cannot be derived from the knowledge base.", [], tr + ["Not derivable (closed-world assumption)"], 'yes/no + inference', 0.6)

def loc_yn(kb, ent, target):
    for o, path in chain(kb, ent, 'located_in'):
        if subset(target, o):
            return mk(kb, f"Yes. {path[0]['s']} is located in {o}.", path, ["Goal: located_in transitivity"] + [T(f) for f in path], 'yes/no + inference')
    return mk(kb, "No - this cannot be derived from the knowledge base.", [], ["located_in closure does not contain target"], 'yes/no + inference', 0.6)

def where(kb, ent):
    ch = chain(kb, ent, 'located_in')
    if not ch: return None
    parts = [o for o, _ in ch]; path = ch[-1][1]
    ans = f"{path[0]['s']} is located in {parts[0]}" + "".join(f", which is in {p}" for p in parts[1:]) + "."
    return mk(kb, ans, path, ["Rule: WHERE -> located_in, applying transitivity"] + [T(f) for f in path], 'where + transitivity')

def creator(kb, ent):
    fs = find(kb, ent, ['created_by'])
    if not fs: return None
    return mk(kb, "; ".join(f"{f['s']} was created by {f['o']}" for f in fs) + ".", fs, ["Rule: WHO-created -> created_by"] + [T(f) for f in fs], 'who')

def when(kb, ent):
    ent = re.sub(r'\s+(?:\w+ed|born|built)$', '', ent)
    fs = find(kb, ent, ['happened_in'])
    if not fs: return None
    return mk(kb, kb.sentences[fs[0]['sid']], fs[:1], ["Rule: WHEN -> happened_in"] + [T(fs[0])], 'when')

def causes_of(kb, ent):
    fs = [f for f in kb.facts if f['r'] == 'causes' and (sim(ent, f['o']) >= .5 or subset(ent, f['o']))]
    if not fs: return None
    return mk(kb, "; ".join(f"{f['s']} causes {f['o']}" for f in fs) + ".", fs, ["Rule: WHAT-causes -> reverse lookup on causes"] + [T(f) for f in fs], 'cause lookup')

def effects(kb, ent):
    ch = chain(kb, ent, 'causes')
    if not ch: return None
    path = ch[-1][1]; parts = [o for o, _ in ch]
    ans = f"{path[0]['s']} causes {parts[0]}" + "".join(f", which in turn causes {p}" for p in parts[1:]) + "."
    return mk(kb, ans, path, ["Rule: effects -> transitive closure of causes"] + [T(f) for f in path], 'effects + chaining')

def has(kb, ent):
    own = find(kb, ent, ['has']); facts, items, tr = list(own), [f['o'] for f in own], [T(f) for f in own]
    for o, path in chain(kb, ent, 'is_a'):
        tr += [T(f) for f in path]
        for f in kb.facts:
            if f['r'] == 'has' and subset(f['s'], o) and f not in facts:
                items.append(f"{f['o']} (inherited from {f['s']})"); facts += [f] + path; tr.append("Inherit: " + T(f))
    if not items: return None
    return mk(kb, f"{ent.title()} has " + "; ".join(items) + ".", facts, ["Rule: HAS + property inheritance via is_a"] + tr, 'inheritance')

def used(kb, ent):
    fs = find(kb, ent, ['used_for'])
    if not fs: return None
    return mk(kb, "; ".join(f"{f['s']} is used for {f['o']}" for f in fs) + ".", fs, ["Rule: used_for lookup"] + [T(f) for f in fs], 'used_for')

def define(kb, ent):
    fs = find(kb, ent, ['is_a', 'property'])
    if not fs: return None
    ans = "; ".join(f"{f['s']} is {art(f['o']) + ' ' if f['r'] == 'is_a' else ''}{f['o']}" for f in fs) + "."
    return mk(kb, ans, fs, ["Rule: definition -> is_a / property facts"] + [T(f) for f in fs], 'definition')

RULES = [
    (r'^(?:is|are|was|were) (.+?) (?:located |situated )?in (.+)$', loc_yn),
    (r'^(?:is|are|was|were) (.+?) (?:an?|the) (.+)$', isa_yn),
    (r'^where (?:is|are|was|were) (.+)$', where),
    (r'^(?:who|which person) (?:created|founded|invented|developed|wrote|built|designed|established|discovered) (.+)$', creator),
    (r'^when (?:was|were|did|is) (.+)$', when),
    (r'^what (?:causes?|leads? to|results? in) (.+)$', causes_of),
    (r'^what (?:does|do) (.+?) (?:cause|lead to|result in|produce)$', effects),
    (r'^what (?:does|do) (.+?) (?:have|contain|include|consist of)$', has),
    (r'^what (?:is|are) (.+?) used (?:for|to)$', used),
    (r'^(?:what|who) (?:is|are|was|were) (.+)$', define),
    (r'^(?:define|explain|describe|tell me about) (.+)$', define),
]

def search(kb, q):
    """Fallback heuristic search: rarity-weighted keyword overlap over sentences."""
    qk = set(keys(q))
    if not qk: return None
    N = len(kb.sentences)
    idf = {k: math.log((N + 1) / (len(kb.index.get(k, ())) + 1)) + 1 for k in qk}
    score = {}
    for k in qk:
        for sid in kb.index.get(k, ()): score[sid] = score.get(sid, 0) + idf[k]
    if not score: return None
    sid = max(score, key=score.get)
    cover = score[sid] / sum(idf.values())
    if cover < 0.5: return None
    return mk(kb, kb.sentences[sid], [{'sid': sid}], [f"No rule matched; heuristic keyword search, coverage={cover:.2f}"], 'keyword search', cover)

def ask(kb, question):
    q = re.sub(r'\s+', ' ', question).strip().rstrip('?!. ').lower()
    for pat, fn in RULES:
        m = re.match(pat, q)
        if m:
            r = fn(kb, *[clean(g) for g in m.groups()])
            if r: return r
    return search(kb, q) or dict(answer="I don't know - this is not stated in the document.", rule='no match',
                                 confidence=0.0, evidence=[], trace=['No rule matched and search found no relevant sentence'])
