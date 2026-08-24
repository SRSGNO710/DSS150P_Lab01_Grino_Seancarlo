# Source Profile - Interpretation
## customers.csv (250 rows, 7 columns, 17.76 KB)

1. **`customer_id` cannot be trusted as a unique key as-is.** 247 distinct
   values were found across 250 rows, and inspecting the collisions shows
   `C0090` is assigned to two different people (Paolo Aquino, Marikina vs.
   Hannah Reyes, Caloocan) with different signup dates. This is not just a
   duplicate row - it is a genuine key collision. If a future pipeline uses
   `customer_id` as a PostgreSQL primary key or as a join key against
   `orders.json`, this row would either fail on insert or silently blend two
   different customers' data. This must be resolved (re-issue IDs, or add a
   surrogate key) before `customer_id` can be trusted as a primary key.
2. **`email` (3 nulls) and `city` (2 nulls) are optional in practice, whatever the
   business intent was.** A future contract should mark these `nullable: true`
   unless the source owner confirms they're mandatory. Two fully duplicated
   rows were also found, which suggests either a genuine repeat export or an
   upstream export bug - worth a question back to the source owner rather than
   silently deduplicating.

## orders.json (250 rows, 9 columns, 76.11 KB)

1. **The `shipping` field is a nested object (`region`, `method`), not a flat
   column**, which is exactly the kind of structure CSV cannot represent but
   JSON can. Any pipeline loading this into a relational table needs an
   explicit decision: flatten into `shipping_region`/`shipping_method`
   columns, or store as JSONB. `pandas.read_json` loads it as a Python dict
   per row, which is why `.duplicated()` fails on the raw dataframe until the
   nested column is excluded or stringified - a concrete sign that flattening
   is necessary before this can go into a standard SQL table.
2. **Referential integrity is already broken in this snapshot**: 3 of 250
   orders (1.2%) reference a `customer_id` that does not exist in
   `customers.csv`. A pipeline that joins these two sources needs an explicit
   policy (reject, quarantine, or accept-as-orphan) rather than assuming every
   order will always match a known customer. `order_id` itself has zero
   duplicates and is a much safer primary-key candidate than
   `customer_id` was in the customers file.

## products.parquet (200 rows, 7 columns, 14.31 KB)

1. **This particular Parquet file carries no column-level statistics in its
   footer metadata** (no min/max/null-count were written by its generator),
   which meant those numbers had to be computed from the actual data rather
   than trusted from the file's self-describing metadata - a reminder that
   "Parquet is self-describing" covers schema/types reliably, but not
   necessarily data-quality statistics, which depend on what the specific
   writer chose to emit.
2. **No nulls and no duplicate rows were found**, and `product_id` is unique
   across all 200 rows - of the three sources, this one currently looks the
   cleanest and most ready for direct loading. `unit_price` ranges from
   392.85 to 84,796.84, which is a wide range worth flagging to the source
   owner as a plausibility check (is that upper bound a real product price or
   a data-entry outlier?).
