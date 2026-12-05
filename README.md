# ReachPilot — thoughtful startup introductions

An original, local-first cold outreach tool for students and early-career engineers targeting Indian startups. The project is inspired by the workflow in Proofr's assignment and Mapped's public FAQ, not a replica of its interface.

## What works

- Enter a profile manually, load an editable fictional candidate, or extract facts from a text-based PDF/TXT/pasted resume.
- Review and save facts, rank founders by relevant skills, interests, preferred city, and exact education/employer keywords.
- Explore 41 founder profiles across 22 Indian startups, with source links and evidence-based reasons.
- Write editable drafts with three tones using deterministic templates, optionally rewritten by local Qwen 2.5 1.5B via Ollama.
- Review and approve a test email. Capture a real RFC 5322/MIME .eml file locally; optionally send a real test email only to your own configured mailbox.
- Persist drafts and test outcomes in SQLite and manually update replies/interviews.
- Search and filter by company, founder, sector and tags.

## Run on Windows (PowerShell)

Install Python 3.10+ if not installed. From the extracted ReachPilot folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

Open http://127.0.0.1:8000. The server works without third-party dependencies if PDF import is not needed. No API keys or paid service required.

macOS/Linux:
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py
```

## Demo in 90 seconds

1. Click **My profile**, load the example candidate or upload your own resume; review and save.
2. In **Discover**, filter by sector and inspect the top-ranked founder.
3. Click **View profile**; confirm the source and matching reasons.
4. Generate a personalized email, edit the text, then approve the test.
5. Click **Capture test email** and open **Outreach tracker**.
6. Download the .eml file and inspect it in your mail client. This is a capture, not actual delivery. Manually mark an outcome to demo the tracking workflow.
7. Refresh to demonstrate persistence.

## Optional actual open model

Install Ollama from https://ollama.com/download. Download the Apache-2.0 model:
```bash
ollama pull qwen2.5:1.5b
ollama serve
```
If Ollama is already running, skip the second command. In the composer, enable the local Qwen checkbox. A constrained rewrite request is made to the local server; if the model is not installed, unavailable or returns implausible text length, the grounded template remains available. Review all model output. No resume is sent to a cloud AI API. Model details: https://ollama.com/library/qwen2.5:1.5b

The default templates work offline. This package does not bundle or claim to have run the ~986 MB model in the build environment.

## Optional test send to yourself (local use only)

Configure your own email provider's SMTP SSL credentials in your shell. Example for PowerShell:
```powershell
$env:TEST_EMAIL="your-own-email@example.com"
$env:SMTP_USER=$env:TEST_EMAIL
$env:SMTP_HOST="your-provider-smtp-host"
$env:SMTP_PORT="465"
$env:SMTP_PASSWORD="your-provider-app-password"
.\.venv\Scripts\python.exe server.py
```
Use your provider's official instructions to set up an app password if needed. Do not commit passwords. The server uses the same real email as sender and recipient, never the founder email. The button appears only if the relevant environment configuration is present. The local capture mode requires no credentials. Do not enable SMTP on an exposed public server.

## Data and contact verification

Each startup record in `data/startups.json` contains a traceable public YC source. Tags are editorial estimates of relevant engineering areas, not verified personal skills or job openings. No scraped private profiles or generated personal email guesses are included.

```bash
python verify_contacts.py
pip install dnspython
python verify_contacts.py --mx
```

The first command validates syntax and prints source evidence. The optional second audit uses DNS MX queries; MX is domain-level evidence only. It does not verify the existence or ownership of a mailbox. Shared professional inboxes are deduplicated. Missing contacts remain unknown and are never used for delivery. No real founders were contacted.

## Architecture

```text
Browser (HTML, CSS, JS) -> Python HTTP/JSON API
                         |-> Resume parser (optional pypdf)
                         |-> Source-backed dataset + ranking engine
                         |-> Template composer / optional Ollama
                         |-> SQLite (profiles and outreach)
                         |-> EML capture / self-only SMTP
```

- `engine.py`: extraction, normalization, ranking, template/optional model generation
- `server.py`: HTTP endpoints, validation, session cookies, database, safe mail transport
- `static/`: responsive UI and API integration
- `data/`: curated founder JSON and contact audit
- `verify_contacts.py`: syntax and optional DNS audit
- `tests/`: unit tests and full HTTP integration test

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover extraction, ranked scores, explanation, draft grounding, safe fallback, test recipient, SMTP allowlist, session isolation, review requirement, message capture, tracking and persistence. JavaScript syntax can be checked using `node --check static/app.js`.

## Deployment

The assignment accepts a GitHub link with clear setup steps. This local-first prototype is intentionally simple, not production hardened. It has browser session isolation but no user accounts or TLS termination. Do not host publicly with SMTP enabled. For a production deployment use a WSGI/ASGI server, proper authentication, CSRF controls, HTTPS, persistent managed database, secret management, safe upload limits and rate limits.

## Limitations

The dataset covers seven Indian cities but remains a limited sample. Public professional contact evidence exists for three distinct addresses, but mailbox deliverability remains unknown. The candidate reports a successful local model test and Gmail self-send. Statuses are manual; no automated live inbox integration. A reference account walkthrough still needs to be completed. This was developed with AI coding assistance; review the code, modify it yourself and disclose the assistance honestly in your submission.
