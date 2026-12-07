# Business Inquiry Analyzer

Week 1 project for the Devatrix AI Engineer and Forward Deployed Engineer fellowship.

Software-house client inquiries arrive as unstructured text (email, WhatsApp, web forms). This tool turns those messages into validated structured records and compares a simple prompt with a schema-guided prompt. Absent fields stay null so a person can follow up. The model is not asked to invent a budget.

This repository is built in phases. The tree below is the Phase 0 scaffold. Application code, the inquiry dataset, tests, and the evaluation report come in later phases. Numbers in the final report will come only from actual runs.

## Layout

| Path | Purpose |
| --- | --- |
| `src/` | Application code |
| `data/` | Synthetic inquiries and the annotation guide |
| `tests/` | Pytest suite (no live API calls) |
| `outputs/` | Exported records and evaluation artifacts |
| `outputs/cache/` | On-disk model response cache (gitignored) |
| `reports/` | Prompt iteration log and comparison report |

## Setup

Python 3.11 or newer is required (`google-genai` 3.7.0).

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

macOS / Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Then set `GEMINI_API_KEY` and `MODEL_ID` in the local `.env` file. Do not commit `.env`.

The same install is `make setup`.

## Status

Phase 0 only. Later phases add configuration, the schema, the dataset, the extractor, the pipeline, tests, and the evaluation.
