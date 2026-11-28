Rule-based Document QA System (AID201A, Assignment 1)

No NLP libraries, no RAG. Techniques: rule-based information extraction -> semantic-network KB (triples + inverted index); question typing by rules; forward chaining (transitive is_a / located_in / causes), property inheritance, heuristic keyword search as fallback.

Run
python -m venv venv
venv\Scripts\activate        (Windows)   |   source venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
python app.py                -> open http://127.0.0.1:5000

Click "Load sample" -> "Build Knowledge Base" -> ask questions -> "Run test set".

Files

app.py (Flask server) | kb.py (document processing + KB) | reasoner.py (question processing + inference) evaluate.py (metrics) | templates/ + static/ (UI) | sample_docs/ | tests/test_questions.json