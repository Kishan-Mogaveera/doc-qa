"""Document processing + Knowledge Base construction (rule-based, no NLP libs)."""
import re, collections

STOP = set("a an the of in on at to is are was were be been and or for with by as from "
           "that this it its which who whom what when where why how does do did".split())

def stem(w):                       # crude normaliser: plural 's' removal
    return w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w

def keys(text):                    # keyword set used for matching and indexing
    return [stem(w) for w in re.findall(r"[a-z0-9\-]+", text.lower()) if w not in STOP]

def clean(t):
    return re.sub(r'^(?:an?|the)\s+', '', t.strip(), flags=re.I).strip(' ,;:.')

def split_sentences(text):
    text = re.sub(r'\s+', ' ', text)
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', text) if len(s.strip()) > 3]

# Extraction rules: (regex, relation). First match wins -> order = priority.
RULES = [
    (r'^(?P<s>.+?) (?:is|are) (?:located|situated|found) in (?P<o>.+)$', 'located_in'),
    (r'^(?P<s>.+?) (?:was|were) (?:founded|established|created|invented|developed|written|built|discovered|designed) by (?P<o>.+)$', 'created_by'),
    (r'^(?P<s>.+?) (?:was|were) (?:founded|established|created|invented|developed|built|born|released|published) in (?P<o>.+)$', 'happened_in'),
    (r'^(?P<s>.+?) (?:is|are) used (?:for|to) (?P<o>.+)$', 'used_for'),
    (r'^(?P<s>.+?) (?:is|are|was|were) (?:an?|the) (?P<o>.+)$', 'is_a'),
    (r'^(?P<s>.+?) (?:causes?|leads? to|results? in|produces?) (?P<o>.+)$', 'causes'),
    (r'^(?P<s>.+?) (?:has|have|contains?|includes?|consists of) (?P<o>.+)$', 'has'),
    (r'^(?P<s>.+?) (?:is|are) (?P<o>[^,]+)$', 'property'),
]

def extract(sent):
    s = sent.strip().rstrip('.!?')
    for pat, rel in RULES:
        m = re.match(pat, s, re.I)
        if m:
            subj, obj = clean(m.group('s')), clean(m.group('o'))
            if subj and obj and len(subj.split()) <= 6:
                return {'s': subj, 'r': rel, 'o': obj}
    return None

class KnowledgeBase:
    """Semantic network of (subject, relation, object) triples + inverted index."""
    def __init__(self): self.reset()
    def reset(self):
        self.sentences, self.facts = [], []
        self.index = collections.defaultdict(set)
    def build(self, text):
        self.reset()
        for sid, s in enumerate(split_sentences(text)):
            self.sentences.append(s)
            for k in set(keys(s)): self.index[k].add(sid)
            f = extract(s)
            if f: f['sid'] = sid; self.facts.append(f)
    def summary(self):
        ents = {f['s'].lower() for f in self.facts} | {f['o'].lower() for f in self.facts if f['r'] in ('is_a', 'located_in', 'created_by')}
        return dict(sentences=len(self.sentences), facts=len(self.facts), entities=len(ents),
                    keywords=len(self.index),
                    triples=[{k: f[k] for k in ('s', 'r', 'o')} for f in self.facts])
