import json, os
from flask import Flask, request, jsonify, render_template
from kb import KnowledgeBase
from reasoner import ask
from evaluate import run_eval

BASE = os.path.dirname(os.path.abspath(__file__))
# static_folder is used locally; on Vercel, files are served from public/ instead
app = Flask(__name__, static_folder=os.path.join(BASE, 'public', 'static'), static_url_path='/static')

def make_kb(text):
    """Serverless = no shared memory between requests, so rebuild the KB (takes ~1 ms)."""
    kb = KnowledgeBase(); kb.build(text); return kb

def read_upload(f):
    if f.filename.lower().endswith('.pdf'):
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(f).pages)
    return f.read().decode('utf-8', 'ignore')

@app.route('/')
def index(): return render_template('index.html')

@app.get('/api/sample')
def sample():
    return jsonify(text=open(os.path.join(BASE, 'sample_docs', 'sample.txt'), encoding='utf-8').read())

@app.post('/api/build')
def build():
    text = request.form.get('text', '')
    f = request.files.get('file')
    if f and f.filename: text = read_upload(f)
    if not text.strip(): return jsonify(error='No document provided'), 400
    d = make_kb(text).summary(); d['text'] = text      # client keeps the text
    return jsonify(d)

@app.post('/api/ask')
def api_ask():
    d = request.get_json(silent=True) or {}
    if not d.get('text', '').strip(): return jsonify(error='Build the knowledge base first'), 400
    return jsonify(ask(make_kb(d['text']), d.get('question', '')))

@app.post('/api/evaluate')
def api_eval():
    d = request.get_json(silent=True) or {}
    if not d.get('text', '').strip(): return jsonify(error='Build the knowledge base first'), 400
    tests = json.load(open(os.path.join(BASE, 'tests', 'test_questions.json'), encoding='utf-8'))
    return jsonify(run_eval(make_kb(d['text']), tests))

if __name__ == '__main__':
    app.run(debug=True)
