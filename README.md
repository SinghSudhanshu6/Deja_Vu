# Déjà Vu

**Explainable similar-case incident response assistant for account and authentication incidents.**

## Demo video

[▶ Watch the walkthrough](https://drive.google.com/file/d/1hHOdiSVBcFKTM7iolQkDZctOcgZva6dw/view?usp=sharing)

## About

Déjà Vu is an explainable incident response assistant for account and authentication incidents such as credential stuffing, impossible travel and suspicious password resets. Analysts waste time treating every alert as brand new, even though most resemble cases the team has already solved. Déjà Vu turns that history into institutional memory.

When a new incident arrives, the system returns the top three most similar past cases and explains why each one matched. Context matching helps surface cases that fit the situation, not just the wording. Confidence scores are calibrated with isotonic regression, and the system reports "insufficient data" until enough closed cases exist, rather than guessing.

Recommended response playbooks earn trust over time: they graduate when they keep working and are demoted when they fail. DBSCAN clustering groups related incidents into campaigns, so analysts see coordinated attacks instead of isolated alerts. A quality gate and dataset versions keep the knowledge base clean, and lessons learned and prevention tasks close the loop after every case.

Safety is built in. Personal data is masked, every action is written to a tamper-evident audit hash chain, and a simulation mode replays closed cases with automation disabled. Playbook actions are only recorded, never executed, until real connectors are added.

It is built with Django and TF-IDF similarity, with a cyber-themed interface featuring a Three.js background, animated gauges and a command palette, plus a public landing page with separate analyst and admin logins.

## Features

| # | Feature | What it does |
|---|---|---|
| 1 | Explainable matches | Top-3 similar past cases, each with the reasons it matched |
| 2 | Calibration | Isotonic calibration of confidence; shows "insufficient data" until n ≥ 20 |
| 3 | Context matching | Prefers cases that fit the situation, not just the text |
| 4 | Playbook graduation / demotion | Playbooks are promoted when they work and demoted when they fail |
| 5 | Campaign detection | DBSCAN clustering groups related incidents |
| 7 | Quality gate + dataset versions | Keeps the case library clean and traceable |
| 8 | Lessons and prevention tasks | Follow-up actions captured after each case |
| 9 | Dashboard | Overview of cases, matches, playbooks and metrics |
| 10 | PII masking + audit chain | Sensitive data masked; hash-chained audit log |
| 11 | Simulation | Replays closed cases with automation disabled |
| 12 | Auth-incident niche | Focused on account and authentication incidents |

## Quick start

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed        # demo users + 40 synthetic cases + playbooks
python manage.py runserver   # http://127.0.0.1:8000
```

### Demo accounts

Created by `seed` for local use only. The password for all three is `changeme123`.

| Role | Username |
|---|---|
| Admin | `admin` |
| Analyst | `analyst1` |
| Analyst | `analyst2` |

> **Change the seed passwords and set `SECRET_KEY` and `DEBUG=0` before any real use.**

## Commands

| Command | Purpose |
|---|---|
| `python manage.py evaluate` | Top-3 retrieval accuracy, reliability table and metrics |
| `python manage.py simulate` | Replay closed cases with automation disabled |
| `python manage.py verify_audit` | Check the audit hash chain |
| `python manage.py test` | Run the test suite |

## Public landing page and login

- `/` is a public landing page (no login needed). Visitors choose **Analyst login** or **Admin login** (`/login/?role=analyst` or `/login/?role=admin`).
- The admin portal only accepts staff accounts. The analyst portal accepts any account.
- The dashboard lives at `/dashboard/` and requires login. Logging out returns to the landing page.

## Frontend (cyber UI)

Templates extend `templates/base.html`. Styling and behaviour live in `static/`:

- `static/css/cyber.css`: theme (dark navy, ice-cyan signal colour, amber/red for warnings)
- `static/js/scene3d.js`: Three.js background with a memory core, orbiting incident nodes, similarity links and a kill-switch red mode
- `static/js/ui.js`: animated gauges and bars, table search, Ctrl+K command palette, boot log

Three.js (cdnjs) and Google Fonts load from CDNs, so the browser needs internet access. If WebGL is unavailable, the page falls back to a plain gradient. Reduced-motion users get a still frame.

## Deployment (PythonAnywhere)

1. Run `python manage.py collectstatic`.
2. On the Web tab, add a Static files entry: URL `/static/` → directory `<project>/staticfiles`.

## Roadmap

Not built yet, with the extension point for each:

- **Real connectors:** `playbooks/services.py::_simulate` only records actions today.
- **External enrichment** (AbuseIPDB, VirusTotal, MaxMind, NVD): the MITRE technique is currently mapped by incident type only.
- **Embeddings:** TF-IDF is used now. Swap in sentence-transformers + pgvector in `similarity/engine.py`.
- **Infrastructure:** MFA, Celery/Redis, webhook/syslog ingestion, PostgreSQL.
