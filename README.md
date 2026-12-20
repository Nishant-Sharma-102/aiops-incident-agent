# 🤖 Agentic AI Lead Intelligence Pipeline

> My first **AIOps** project: a multi-agent pipeline that discovers businesses across
> **20 countries and 22 niches**, verifies who has no official website, checks for active
> advertising, scores each lead and produces export-ready reports — automatically.

![Architecture](docs/images/1_architecture.png)

## Why this exists

Checking by hand whether a business has an official website, and whether it is actively
advertising, takes hours per market. This project automates it using specialised agents
that work **only from real API data** — never from a language model's memory — so no
business names, phone numbers or ad links are ever invented.

## The agents

| # | Agent | Responsibility | Code |
|---|---|---|---|
| 1 | **Discovery** | Finds businesses per country/niche (Google Places, Yelp) | `sources/google_places.py`, `sources/yelp.py` |
| 2 | **Verification** | Confirms the business has no official website; merges and dedupes sources | `merge.py` |
| 3 | **Evidence** | Looks for active ads in the Meta Ad Library | `sources/meta_ads.py` |
| 4 | **Scoring** | Ranks leads by priority | `scoring.py` |
| 5 | **Reporting** | Exports XLSX, CSV and a Markdown summary | `export.py` |

`main.py` orchestrates the whole run.

## Production workflow

![Workflow](docs/images/2_workflow.png)

Ingest → cache → merge & dedupe → verify → score → export. Results are cached per
country/niche so re-runs don't burn API quota, and missing optional keys degrade
gracefully (the stage is skipped and logged).

## MCP + RAG

![MCP and RAG](docs/images/3_mcp_rag.png)

- **Grounded generation (RAG principle):** agents retrieve real data first (live API
  results, cached records, reference docs) and only report what was retrieved.
- **MCP:** the project was built and operated with agents connected to external tools
  through the Model Context Protocol. <!-- TODO: name the MCP servers/tools you used -->

## Results

![Results](docs/images/4_results.png)

## Quick start

```bash
git clone https://github.com/Nishant-Sharma-102/agentic-lead-intelligence.git
cd agentic-lead-intelligence
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt

cp .env.example .env   # add your own API keys, then export them as env variables
```

PowerShell:

```powershell
$env:GOOGLE_PLACES_API_KEY = "..."
$env:YELP_API_KEY = "..."        # optional
$env:META_ACCESS_TOKEN = "..."   # optional
```

Smoke test first (real API calls cost quota):

```bash
python main.py --countries "United States" --niches "Restaurants" --max-per-niche 5
```

Full sweep: `python main.py`. Outputs land in `output/`.

## Run with Docker

```bash
docker build -t agentic-lead-intelligence .
docker run --rm --env-file .env -v "$(pwd)/output:/app/output" -v "$(pwd)/cache:/app/cache" \
  agentic-lead-intelligence --countries "United States" --niches "Restaurants" --max-per-niche 5
```

Or with Compose: `docker compose run --rm leadgen --max-per-niche 5`

## AIOps observability

Every run writes `output/run_metrics.json` (duration, leads collected, warnings, errors and an
`ok`/`degraded` status) so schedulers and monitoring tools can alert on failed or degraded runs.
A GitHub Actions workflow (`.github/workflows/ci.yml`) checks that the code imports and the Docker image builds on every push.

## Responsible use

- Uses official APIs only. Facebook/Instagram pages are **not** scraped.
- No lead data or API keys are committed to this repo (see `.gitignore`).
- Respect each API's terms of service and applicable privacy / anti-spam laws
  (GDPR, CAN-SPAM, etc.) before contacting any business.

## Roadmap

- [x] Run metrics (`run_metrics.json`)
- [ ] Alerting on degraded runs
- [ ] Scheduled runs
- [ ] More agents
- [ ] Dashboard

## Tech stack

Python · Google Places API · Yelp Fusion · Meta Ad Library · pandas · openpyxl · MCP · Agentic AI

## License

MIT
