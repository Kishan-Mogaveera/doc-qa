let DOC = '';
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(url, opt) {
  const r = await fetch(url, opt), j = await r.json();
  if (!r.ok) throw new Error(j.error || 'Error'); return j;
}
$('sample').onclick = async () => { $('doc').value = (await api('/api/sample')).text; };
$('build').onclick = async () => {
  const fd = new FormData(); fd.append('text', $('doc').value);
  if ($('file').files[0]) fd.append('file', $('file').files[0]);
  try {
    const j = await api('/api/build', {method: 'POST', body: fd}); DOC = j.text;
    $('stats').textContent = `${j.sentences} sentences · ${j.facts} facts · ${j.entities} entities · ${j.keywords} indexed keywords`;
    $('kbwrap').innerHTML = '<table><tr><th>Subject</th><th>Relation</th><th>Object</th></tr>' +
      j.triples.map(t => `<tr><td>${esc(t.s)}</td><td><code>${esc(t.r)}</code></td><td>${esc(t.o)}</td></tr>`).join('') + '</table>';
  } catch (e) { $('stats').textContent = e.message; }
};
async function ask() {
  try {
    const j = await api('/api/ask', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question: $('q').value, text: DOC})});
    $('out').innerHTML = `<div class="answer">${esc(j.answer)}</div>
      <span class="badge">rule: ${esc(j.rule)}</span> <span class="badge">confidence: ${j.confidence}</span>
      <h4>Reasoning trace</h4><ol>${j.trace.map(t => `<li>${esc(t)}</li>`).join('')}</ol>
      <h4>Evidence from document</h4><ul>${j.evidence.map(t => `<li>${esc(t)}</li>`).join('') || '<li class="muted">none</li>'}</ul>`;
  } catch (e) { $('out').innerHTML = `<p class="bad">${esc(e.message)}</p>`; }
}
$('ask').onclick = ask; $('q').onkeydown = e => { if (e.key === 'Enter') ask(); };
$('eval').onclick = async () => {
  try {
    const j = await api('/api/evaluate', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text: DOC})});
    const m = (l, v) => `<div class="metric"><b>${v ?? '-'}</b>${l}</div>`;
    $('evalout').innerHTML = `<div class="metrics">${m('Accuracy', j.accuracy)}${m('Precision', j.precision)}${m('Recall', j.recall)}${m('F1', j.f1)}${m('Rejection acc.', j.rejection_accuracy)}${m('Avg ms', j.avg_ms)}</div>
      <div class="scroll"><table><tr><th>Question</th><th>Answer</th><th>Rule</th><th></th></tr>` +
      j.rows.map(r => `<tr><td>${esc(r.q)}</td><td>${esc(r.answer)}</td><td><code>${esc(r.rule)}</code></td><td class="${r.correct ? 'ok' : 'bad'}">${r.correct ? '✔' : '✘'}</td></tr>`).join('') + '</table></div>';
  } catch (e) { $('evalout').innerHTML = `<p class="bad">${esc(e.message)}</p>`; }
};
