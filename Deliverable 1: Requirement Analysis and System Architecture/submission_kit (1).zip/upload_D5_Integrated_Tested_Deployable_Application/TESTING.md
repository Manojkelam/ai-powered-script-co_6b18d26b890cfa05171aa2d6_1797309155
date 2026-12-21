# Test Documentation

## Strategy
| Level | What is checked | How |
|---|---|---|
| Unit | Script loading and validation, JSON extraction, report normalisation, prompt building, ground-truth file | pytest |
| Integration | Indexing into Qdrant, persistence, top-5 retrieval with metadata, report generation, error handling | pytest with a mock embedding model and a fake LLM (no network, no API key) |
| Functional (manual) | End-to-end behaviour in the Streamlit app with real embeddings and Gemini | Test cases FT1 to FT12 below |

## How to run
```
pytest -q            # all 24 tests
pytest -v            # test names
python check_setup.py
```

## Automated test inventory (24 tests)
| File | Test | Purpose |
|---|---|---|
| test_data_loader.py | test_sample_script_loads | Sample script loads, has at least 10 scenes and scene ids such as E1S1 |
| test_data_loader.py | test_character_index | Character index maps characters to scene ids |
| test_data_loader.py | test_missing_file | Missing script file raises FileNotFoundError |
| test_data_loader.py | test_invalid_json | Invalid JSON raises ValueError |
| test_data_loader.py | test_missing_field | Scene without required fields raises ValueError |
| test_report.py | test_extract_plain_json | Plain JSON is parsed |
| test_report.py | test_extract_fenced_json_with_prose | JSON inside a markdown fence with extra text is parsed |
| test_report.py | test_extract_bad_raises (3 cases) | Empty text, text without JSON and broken JSON raise ReportParseError |
| test_report.py | test_normalization | Type, severity and related scenes are normalised |
| test_report.py | test_defaults_and_sorting | Missing values get defaults; contradictions sorted High, Medium, Low |
| test_report.py | test_empty_contradictions_ok | Empty list means no contradiction |
| test_report.py | test_contradictions_must_be_list | Non-list contradictions are rejected |
| test_report.py | test_prompt_contains_scene_and_query | Prompt contains scene ids, the query and the JSON-only instruction |
| test_engine_integration.py | test_index_persisted_and_retrieval_top5 | Index is stored in Qdrant; retrieval returns exactly 5 scenes with metadata |
| test_engine_integration.py | test_analyze_with_fenced_json | Full analysis path returns a validated report |
| test_engine_integration.py | test_bad_json_raises_friendly_error | Malformed model output is retried once, then a friendly EngineError is raised |
| test_engine_integration.py | test_empty_query | Empty query raises EngineError |
| test_engine_integration.py | test_rebuild_reindexes_with_same_client | Index can be rebuilt with the already open Qdrant client and retrieval still returns 5 scenes |
| test_engine_integration.py | test_get_client_reuses_one_instance | One shared Qdrant client per folder, avoiding the local-mode lock error |
| test_ground_truth.py | test_ground_truth_has_seven_entries | Seven planted contradictions are listed |
| test_ground_truth.py | test_ground_truth_scenes_exist_in_script | Every referenced scene exists in the script |
| test_ground_truth.py | test_ground_truth_values_are_valid | Types and severities are valid values |

Result of the automated run (Python 3.12, Linux, mock embeddings, fake LLM): **24 passed**.

## Manual functional test cases
| ID | Steps | Expected result |
|---|---|---|
| FT1 | Ask "Does Arjun's car stay consistent across episodes?" | Object Continuity finding, scenes E1S1, E1S4, E2S1 (red Swift versus blue i20) |
| FT2 | Ask "Does Meera know about the brass key before Arjun tells her?" | Character contradiction involving E1S1, E1S2, E2S2 |
| FT3 | Ask "Are there timeline conflicts about the shipment arrival?" | Timeline conflict involving E1S3, E2S4, E3S1 |
| FT4 | Ask "Does Inspector Rao's relationship with Kiran stay consistent?" | Dialogue conflict involving E1S2, E2S3, E3S3 |
| FT5 | Ask "Is Arjun's revolver handled consistently?" | Object continuity involving E1S2, E1S5, E2S4 |
| FT6 | Ask "Does Arjun's handedness stay consistent?" | Character contradiction involving E1S1, E2S4 |
| FT7 | Ask "Has Meera ever been inside the harbour warehouse?" | Storyline inconsistency involving E1S1, E3S2 |
| FT8 | Click Analyze with an empty question | Warning asking for a question; no crash |
| FT9 | Remove the API key from `.env`, restart the app and ask a question | Message that GOOGLE_API_KEY is missing |
| FT10 | Open the Script Metadata Explorer and filter by episode and character | Scene table, timeline and character cards update correctly |
| FT11 | After a report, click Download report (JSON) | Valid JSON file with query, retrieved scenes and report |
| FT12 | Click Rebuild vector index in the sidebar | Index rebuilt without error |

Because LLM output is not deterministic, the check for FT1 to FT7 is that the correct contradiction type and scenes are identified; the wording may vary. Reference answers are in `data/ground_truth.json`.
