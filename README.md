# DSS150P Lab 01 - Data Lifecycle, Source Profiling, and Basic Data Contract

**Seancarlo Raphael S. Grino:** _[FILL IN - your name]_
**2024102620:** _[FILL IN - your student number]_

## Purpose

This lab walks through the early stages of a data-engineering lifecycle
using four supplied source types (CSV, JSON, Parquet, and a REST API) plus
an instructor-provided PostgreSQL table. It covers: mapping the data
lifecycle, profiling each source's structure and quality, and formalizing
one source into a basic PostgreSQL schema and a written data contract.

## Software requirements

- Python 3.10+
- Docker (for the local PostgreSQL instance)
- Git
- Packages listed in `requirements.txt`: pandas, pyarrow, requests,
  sqlalchemy, psycopg2-binary

## Exact steps to reproduce the environment

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
docker compose up -d
```

Then load the support-ticket seed data:

```bash
docker exec -i <postgres_container_name> psql -U dss150p -d dss150p_lab < sql/seed_support_tickets.sql
```

## Starting and stopping PostgreSQL

```bash
docker compose up -d      # start
docker compose down       # stop (add -v to also remove the data volume)
```

## Running each script

| Script | What it does | Run |
|---|---|---|
| `src/profile_sources.py` | Profiles customers.csv, orders.json, products.parquet (size, shape, dtypes, nulls, duplicates, distinct counts, min/max) and writes `data/evidence/profile_sources_output.txt` | `python src/profile_sources.py` |
| `src/inspect_api.py` | Retrieves the REST API, prints structure/sample, saves `data/raw/api_snapshot.json` | `python src/inspect_api.py` |
| `sql/01_create_schema.sql` | Creates the `lab.customers` table | `psql -U dss150p -d dss150p_lab -f sql/01_create_schema.sql` |
| `sql/02_inspect_inventory_snapshot.sql` | Inspects the instructor-provided `inventory_snapshot` table | `psql -U dss150p -d dss150p_lab -f sql/02_inspect_inventory_snapshot.sql` |

## Description of each source

- **customers.csv** - flat file, 250 customer records, 7 columns. Chosen for
  the formal data contract (`docs/data_contract.yaml`) because profiling
  surfaced concrete, well-evidenced risks (a reused `customer_id`, a few
  nulls) rather than only unknowns.
- **orders.json** - JSON array, 250 order records, 9 fields including a
  nested `shipping` object (`region`, `method`).
- **products.parquet** - columnar file, 200 product records, 7 columns; the
  cleanest of the three profiled sources (no nulls, no duplicates, unique key).
- **REST API** - public `https://jsonplaceholder.typicode.com/posts`, with a
  local fallback server (`src/local_api_server.py` → `http://localhost:8000/api/orders`).
- **PostgreSQL `inventory_snapshot`** - instructor-provided sample table,
  inspected via `sql/02_inspect_inventory_snapshot.sql`.

## Known limitations / unresolved questions

- **This repository's documentation was drafted in a sandboxed environment
  with no outbound network access and no Docker/PostgreSQL available.**
  Concretely, that means:
  - `src/inspect_api.py` (Task 2.3) was written and is ready to run, but was
    **not executed** here - `data/raw/api_snapshot.json` and the
    `retrieved_at_utc` timestamp still need to be produced by running it on
    a network-connected machine.
  - Task 2.4 (PostgreSQL inspection) and Task 3.2 step 1-3 (executing
    `01_create_schema.sql` against the Docker instance, confirming via
    `information_schema.columns`, and saving an evidence screenshot) were
    **not executed** here either - run `sql/02_inspect_inventory_snapshot.sql`
    and `sql/01_create_schema.sql` yourself and save the evidence under
    `data/evidence/`.
  - `pyarrow` could not be installed in this sandbox (no network access to
    PyPI), so `products.parquet` was profiled using a small pure-Python
    Parquet footer/page reader (`parquet_mini.py`) instead of
    `pd.read_parquet`. `src/profile_sources.py` already tries
    `pd.read_parquet` first and only falls back to `parquet_mini.py` if that
    fails, so this should be transparent once you `pip install pyarrow`
    from your own machine.
- **Data-quality findings that need a real answer from a source owner**,
  not just documentation: `customer_id` `C0090` is assigned to two different
  people in `customers.csv`, and 3 of 250 orders in `orders.json` reference a
  `customer_id` that doesn't exist in `customers.csv`. Both are recorded in
  `docs/source_profile.md` and `docs/data_contract.yaml`.
- Git commits, the final `git status` check, and the submission ZIP (Task
  3.5) still need to be done locally, since this environment is not the
  actual course Git repository.
