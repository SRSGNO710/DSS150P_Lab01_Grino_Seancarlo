# Reflection
**1. Which source would be easiest to integrate into a future pipeline, and why?**

`products.parquet` was the easiest of the three. Profiling found zero nulls,
zero duplicate rows, and a unique `product_id` across all 200 records.
Parquet also enforces a fixed schema per file, so a future schema change
would surface immediately as a read error rather than silently passing
through, which is a real advantage over CSV/JSON for pipeline stability.

**2. Which source presents the greatest schema or data-quality risk, and what evidence supports your answer?**

`customers.csv` presents the greatest risk. Profiling showed `customer_id`
has only 247 distinct values across 250 rows, and inspecting the collisions
found that `C0090` is assigned to two genuinely different people (different
names, different cities, different signup dates) - not a harmless repeat
export. That means the field intended as the business primary key cannot
currently be trusted as unique. The file also has nulls in `email` (3 rows)
and `city` (2 rows), plus 2 fully duplicated rows. Compounding this,
`orders.json` contains 3 orders (of 250) whose `customer_id` does not exist
in `customers.csv` at all, meaning any join between the two sources needs an
explicit orphan-handling policy.

**3. What could go wrong if a pipeline is built before the source schema and contract are understood?**

Without profiling first, a pipeline built straight from the sample CSV
pattern in the starter code would likely declare `customer_id` a primary key
and either crash on the first load (constraint violation) or, worse, use an
`INSERT ... ON CONFLICT` pattern that silently overwrites one real customer's
data with another's. Nested JSON like `orders.json`'s `shipping` object could
also be flattened incorrectly or dropped without anyone noticing, since
`pandas.read_json` will happily load it and only fail later, in unrelated
operations like `.duplicated()`. Undiscovered issues like these tend to
surface downstream, in a dashboard or report, where they are far more
expensive to trace back to the source than if caught during profiling.

**4. How do Git, virtual environments, containers, and documentation improve reproducibility for a data-engineering team?**

Git preserves a history of exactly which code produced a given result, so a
teammate (or a future me) can check out the same commit and get the same
behavior. Virtual environments and `requirements.txt` pin the exact library
versions used, which matters directly here - this lab's Parquet-reading
behavior depends entirely on whether `pyarrow` is installed. Containers
(the PostgreSQL Docker setup) remove "works on my machine" database-version
drift. Documentation - the lifecycle map, source inventory, and data contract
- captures decisions and open questions (like the `customer_id` collision)
that would otherwise live only in one person's head and be lost the moment
they're off the project.
