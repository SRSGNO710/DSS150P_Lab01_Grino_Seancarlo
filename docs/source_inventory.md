# Source Inventory
## 1. customers.csv

| Field | Value |
|---|---|
| Source name | customers.csv |
| Source-system type | Flat file export (likely from a CRM or account-management system) |
| Data format | CSV |
| Structured / semi-structured / unstructured | Structured |
| Expected update pattern | Batch (looks like a periodic full/partial export, not real-time) |
| Likely acquisition method | Scheduled file drop / SFTP pickup / manual export, read with `pandas.read_csv` |
| Schema location or schema owner | No schema file supplied; owner unknown - requires confirmation from whichever system exports it (likely CRM/account system owner) |
| Possible primary/business key | `customer_id` |
| Potential schema-evolution risk | New segment values could be added to `customer_segment` without notice; `signup_date` format could change if the export tool changes |
| Potential data-quality risk | `customer_id` is **not reliably unique** - `C0090` appears twice with two different people (Paolo Aquino / Marikina vs. Hannah Reyes / Caloocan). `email` and `city` contain nulls. Two fully duplicated rows exist. |

## 2. orders.json

| Field | Value |
|---|---|
| Source name | orders.json |
| Source-system type | Application/transactional export (e-commerce or order-management system) |
| Data format | JSON (array of objects, one nested `shipping` sub-object per record) |
| Structured / semi-structured / unstructured | Semi-structured (nested `shipping.region` / `shipping.method`) |
| Expected update pattern | Likely incremental/near-real-time in the source system, but supplied here as a batch snapshot |
| Likely acquisition method | API pull or scheduled export, read with `pandas.read_json` or `json.load` |
| Schema location or schema owner | No schema file supplied; owner unknown - requires confirmation from the order-management system owner |
| Possible primary/business key | `order_id`; `customer_id` is a foreign key back to customers.csv |
| Potential schema-evolution risk | The nested `shipping` object could gain/rename fields; `status` is a free-text-like enum (`Pending`, `Packed`, `Shipped`, `Delivered`, `Cancelled`, `Paid`) that could grow without notice |
| Potential data-quality risk | 3 of 250 orders reference a `customer_id` that does not exist in `customers.csv` (referential-integrity gap). `total_amount` should equal `subtotal + shipping_fee`; this was not independently verified for every row. |

## 3. products.parquet

| Field | Value |
|---|---|
| Source name | products.parquet |
| Source-system type | Product catalog / inventory system export |
| Data format | Parquet (columnar) |
| Structured / semi-structured / unstructured | Structured |
| Expected update pattern | Batch (catalog snapshots are usually periodic, not streaming) |
| Likely acquisition method | Scheduled export from the catalog system, read with `pandas.read_parquet` (pyarrow/fastparquet backend) |
| Schema location or schema owner | Schema is self-describing inside the Parquet footer (written by "DSS150P classroom sample generator"); real-world owner would be the catalog system owner |
| Possible primary/business key | `product_id` |
| Potential schema-evolution risk | Parquet enforces a fixed schema per file, so schema drift would surface as a hard read failure in a future file rather than a silent issue - this is actually a strength versus CSV/JSON |
| Potential data-quality risk | No embedded column statistics (min/max/null counts) were written into this file's footer by its generator, so those checks had to be computed by reading the actual data rather than trusted from file metadata. No nulls or duplicate rows found in this snapshot's 200 records. |

## 4. REST API (jsonplaceholder.typicode.com/posts or local fallback)

| Field | Value |
|---|---|
| Source name | Public REST API (`https://jsonplaceholder.typicode.com/posts`) or local fallback (`http://localhost:8000/api/orders`) |
| Source-system type | External web service (public sample API) / local fallback service |
| Data format | JSON |
| Structured / semi-structured / unstructured | Semi-structured |
| Expected update pattern | Unknown - requires confirmation; public sample API, unclear refresh cadence |
| Likely acquisition method | HTTP GET with `requests`, on a schedule (cron/orchestrator) |
| Schema location or schema owner | No formal schema published; owner is the third-party API provider (unknown - requires confirmation) |
| Possible primary/business key | `id` field (typical for the JSONPlaceholder `/posts` resource) |
| Potential schema-evolution risk | Third-party API - fields can change or the endpoint can be deprecated with no contractual notice to this pipeline |
| Potential data-quality risk | No SLA on availability/uptime; response format assumptions (list vs. object) must be checked defensively every call |

**Note:** This sandboxed environment has no outbound network access, so the live retrieval
(`src/inspect_api.py`) could not actually be executed here and `data/raw/api_snapshot.json`
was not produced. `retrieved_at_utc` therefore has no value to record yet - this must be run
from an environment with internet access before submission, and the timestamp filled in below:

`retrieved_at_utc: unknown - requires running src/inspect_api.py from a network-enabled machine`

## 5. PostgreSQL source (`inventory_snapshot`)

| Field | Value |
|---|---|
| Source name | PostgreSQL table `inventory_snapshot` (instructor-provided) |
| Source-system type | Relational database |
| Data format | Relational table (PostgreSQL) |
| Structured / semi-structured / unstructured | Structured |
| Expected update pattern | Unknown - requires confirmation from instructor/source owner |
| Likely acquisition method | SQL query via `sqlalchemy`/`psycopg2` |
| Schema location or schema owner | `information_schema.columns` inside the database itself; owner is the instructor/lab environment |
| Possible primary/business key | Unknown - requires inspection with `information_schema.columns` and constraint queries (see `sql/02_inspect_inventory_snapshot.sql`) |
| Potential schema-evolution risk | Unknown until inspected - depends on constraints found |
| Potential data-quality risk | Unknown until inspected - depends on nullability and row count found |

**Note:** No PostgreSQL/Docker instance is reachable from this sandboxed environment either, so
Task 2.4's table metadata and sample rows could not be captured here. The inspection queries are
provided in `sql/02_inspect_inventory_snapshot.sql` - run them against your local Dockerized
PostgreSQL instance and paste the results into this section before submission.
