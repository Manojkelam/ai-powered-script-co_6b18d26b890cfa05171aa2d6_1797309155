# Script Consistency Checker AI

An AI-powered continuity checker for multi-episode scripts. It uses **Retrieval-Augmented Generation (RAG)** to find character contradictions, object continuity errors, dialogue conflicts, timeline conflicts and storyline inconsistencies, and returns a structured report with severity, explanation, related scenes and a suggested fix.

![Architecture](docs/architecture.png)

## How it works
1. **Offline indexing:** `data/script.json` is loaded, every scene becomes one document with metadata (episode, scene, timeline day, location, characters), embedded with `BAAI/bge-small-en-v1.5` (384 dimensions) and stored in a local persistent **Qdrant** database.
2. **Online query:** the question is embedded, the **top five** most similar scenes are retrieved with **LlamaIndex**, a grounded prompt is sent to **Google Gemini**, the JSON answer is validated and normalised, and **Streamlit** shows the report.

## Tech stack
| Layer | Technology |
|---|---|
| Frontend | Streamlit (glass-style UI, metadata explorer, JSON download) |
| RAG framework | LlamaIndex |
| Vector database | Qdrant (local persistent mode, cosine distance, 384 dimensions) |
| Embeddings | Hugging Face `BAAI/bge-small-en-v1.5` |
| LLM | Google Gemini (Flash model, configurable) |
| Tests | pytest (24 tests) |

## Quick start (Windows / VS Code)
```
python -m venv .venv
.venv\Scripts\Activate.ps1        (PowerShell)   or   .venv\Scripts\activate.bat   (Command Prompt)
pip install -r requirements.txt
copy .env.example .env        (then paste your Gemini API key into .env)
python check_setup.py         (environment health check)
python index_script.py        (optional: build the index; the app also builds it on first launch)
streamlit run app.py
```
macOS/Linux: `source .venv/bin/activate` and `cp .env.example .env`.
The first run downloads the embedding model (about 130 MB). Close the app before running `index_script.py` (Qdrant local mode allows one process at a time).

## Configuration
| Variable | Required | Meaning |
|---|---|---|
| `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) | Yes | Gemini API key, read from the environment, `.env` or Streamlit secrets. Never committed. |
| `GEMINI_MODEL` | No | Overrides the Gemini model name (useful if a model is unavailable for your key). |

## Example questions (sample script "Midnight Harbour")
- Does Arjun's car stay consistent across episodes?
- Does Meera know about the brass key before Arjun tells her?
- Are there timeline conflicts about the shipment arrival?
- Does Inspector Rao's relationship with Kiran stay consistent?
- Is Arjun's revolver handled consistently?
- Does Arjun's handedness stay consistent?

`data/ground_truth.json` lists the 7 contradictions planted in the sample script; they are the reference answers for evaluation.

## Report format
```json
{
  "summary": "Arjun's vehicle changes between episodes.",
  "contradictions": [
    {"type": "Object Continuity", "severity": "High",
     "explanation": "...", "related_scenes": ["E1S1", "E1S4", "E2S1"], "suggested_fix": "..."}
  ]
}
```
Types: Character Contradiction, Object Continuity, Timeline Conflict, Dialogue Conflict, Storyline Inconsistency. Severity: High, Medium, Low. The validator in `report.py` normalises unknown values and retries once if the model output is not valid JSON.

## Project structure
```
app.py             Streamlit UI (report cards, evidence view, metadata explorer, JSON export)
config.py          settings and secure API-key loading
data_loader.py     script JSON loading and validation
engine.py          indexing, top-5 retrieval, Gemini reasoning, retry and error handling
report.py          prompt building, JSON extraction and validation
index_script.py    offline indexing command
check_setup.py     environment smoke test
data/              script.json (sample script), ground_truth.json (planted contradictions)
tests/             unit and integration tests
docs/              Milestone 1 and 2 documents, architecture diagram, TESTING.md
```

## Testing
`pytest -q` runs 24 tests (no API key or internet needed; a mock embedding model and a fake LLM are used): 5 data-loader tests, 10 report/validator tests, 6 integration tests (indexing, persistence, top-5 retrieval, report generation, index rebuild, shared Qdrant client, error handling) and 3 ground-truth tests. Details and manual functional test cases are in [docs/TESTING.md](docs/TESTING.md).

## Performance, security and error handling
- `st.cache_resource` loads the embedding model, Qdrant client and query engine once; `st.cache_data` caches the parsed script and repeated queries.
- The API key is never hard-coded; `.env` and `qdrant_db/` are git-ignored.
- Missing key, Gemini errors, malformed JSON, empty queries, empty retrievals and invalid script files produce friendly messages instead of crashes.
- Model text shown in the UI is HTML-escaped.

## Deliverables map
| Deliverable | Where |
|---|---|
| 1. Requirement analysis and architecture | `docs/Milestone-1-*.docx`, `docs/Task-1.1-*.docx`, `docs/Task-1.2-*.docx`, `docs/architecture.png` |
| 2. Dataset processing and vector database | `data_loader.py`, `engine.py` (`build_index`), `index_script.py`, `data/script.json` |
| 3. Contradiction detection engine | `engine.py`, `report.py`, `config.py`, `data/ground_truth.json` |
| 4. Streamlit application and dashboard | `app.py` |
| 5. Integrated, tested, deployable application | whole repository, `tests/`, `docs/TESTING.md`, `check_setup.py`, this README |
| Milestone 2 (environment setup) | `docs/Milestone-2-*.docx`, `docs/Task-2.*.docx`, `check_setup.py`, `requirements.txt` |

## Known limitations
- Only the top five scenes are analysed per question, so a contradiction that spans more scenes needs a more specific question.
- LLM output is non-deterministic; reports are suggestions for a human editor, not final verdicts.
- Input must be structured JSON; raw PDF or Final Draft screenplays are not parsed.
- Qdrant local mode allows one process at a time.

## Future work
Parsing screenplay files, multi-query retrieval, hosted Qdrant, and a cloud deployment on Google Cloud (Cloud Run for the app, Secret Manager for the key, Vertex AI as the Gemini endpoint).
