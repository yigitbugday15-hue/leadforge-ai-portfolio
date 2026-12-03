# LeadForge AI — Portfolio & Open Source

Local-first lead management for small businesses. Leads, scoring, stages and approval-only outreach drafts — data stays on your machine (SQLite).

**Live demo:** https://cozy-mediumvioletred-fox-78.hostingersite.com
**Store:** https://cozy-mediumvioletred-fox-78.hostingersite.com/#fiyat
**Author:** Yiğit Bug · Türkiye

## What's here
- `website/` — production landing page (static, no build step, dark design system)
- `leadforge-app/` — FastAPI application (SQLite, CSV import/export, scoring, drafts)
- `tests/` — 6 pytest checks (green)
- `n8n-templates/` — 7 production-shaped n8n workflow JSONs (+ validator notes in N8N-PACK.md)
- `requirements.txt`, `LICENSE` (MIT)

## Run locally
```bash
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt
uvicorn leadforge-app.main:app --reload --port 8000
```
Open http://localhost:8000 — no external API keys required.

## Principles
- No fake metrics, no income guarantees.
- No auto-sending: the app writes DRAFTS, a human approves.
- FastAPI + SQLite; no cloud dependency.
- Check live status at the demo URL; source is here to audit.

## License
MIT. Third-party packages keep their own licenses.
