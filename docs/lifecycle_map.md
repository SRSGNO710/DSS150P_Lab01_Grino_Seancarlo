# Data Lifecycle Map
## Lifecycle Table

| Lifecycle Element | What It Means | Example in This Lab | Primary Tool/Artifact | Possible Failure |
|---|---|---|---|---|
| Source system | Where the data originates before any pipeline touches it | `customers.csv`, `orders.json`, `products.parquet`, the public REST API, and the PostgreSQL `inventory_snapshot` table | The source files/systems themselves | Source system changes format or schema without notice; source becomes unreachable |
| Ingestion/acquisition | The act of pulling data out of the source and into pipeline-controlled storage | `pandas.read_csv/read_json`, `requests.get()` against the REST API, a scheduled export from PostgreSQL | `src/profile_sources.py`, `src/inspect_api.py`, `requests`/`sqlalchemy` | Network timeout, auth failure, partial download, rate limiting |
| Storage | Where acquired data is kept before/after processing | `data/raw/` for raw files, `data/raw/api_snapshot.json` for the API capture, the `lab` schema in PostgreSQL for structured storage | Local filesystem, PostgreSQL (`lab` schema) | Disk full, accidental overwrite, no versioning of raw snapshots |
| Processing/transformation | Cleaning, reshaping, joining, or type-casting data into a usable form | Combining `customers.csv` with `orders.json` on `customer_id`; casting `signup_date` to a real date type | A future ETL script (not built in this lab) | Silent type coercion errors, dropped rows on a bad join key, timezone mishandling on timestamps |
| Data quality/validation | Checking that data meets expected structure and business rules before it's trusted downstream | Profiling nulls/duplicates in `profile_sources.py`; CHECK constraints and NOT NULL rules in `01_create_schema.sql`; rules in `data_contract.yaml` | `profile_sources.py`, PostgreSQL constraints, `data_contract.yaml` | Duplicate primary keys slip through (observed: `customer_id` `C0090` appears twice with two different people); nulls in `email`/`city` break downstream joins |
| Delivery | Making validated data available to whoever/whatever needs it next | Serving the `lab.customers` table to an analyst via SQL, or publishing a cleaned extract | PostgreSQL views, a BI tool connection, a scheduled export | Stale delivery (consumer reads before the latest load finishes); no clear "ready" signal for consumers |
| Consumer | The person or system that uses the delivered data | A data analyst building a customer/orders dashboard, or a downstream reporting application | BI dashboard, ad-hoc SQL, another service's API call | Consumer misinterprets an undocumented field; consumer builds logic on a field that later changes meaning |

## Source-to-Consumer Diagram

```
 [CSV: customers.csv]  [JSON: orders.json]  [Parquet: products.parquet]  [REST API]  [PostgreSQL: inventory_snapshot]
          |                     |                       |                    |                    |
          '------------------- and ---------------------'------- and --------'-------- and --------'
                                                          |
                                                          v
                                            +---------------------------+
                                            |   Ingestion / Pipeline    |
                                            | (profile, validate, cast, |
                                            |   join on business keys)  |
                                            +---------------------------+
                                                          |
                                                          v
                                            +---------------------------+
                                            |  Storage / Destination    |
                                            |  PostgreSQL "lab" schema  |
                                            +---------------------------+
                                                          |
                                                          v
                                            +---------------------------+
                                            |  Downstream Consumer      |
                                            |  (analyst dashboard /     |
                                            |   reporting application)  |
                                            +---------------------------+
```

All five supplied source types (CSV, JSON, Parquet, REST API, PostgreSQL) feed into a single
pipeline/process stage, land in a shared storage/destination layer, and are then handed off
to a downstream consumer.
