import sys
import json
from pathlib import Path

import pandas as pd

# Add repo root to sys.path so parquet_mini can be imported
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    from parquet_mini import read_all_columns
except ImportError:
    read_all_columns = None

RAW_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "data" / "evidence"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_products(path: Path) -> pd.DataFrame:
    """Read products parquet file, fallback to parquet_mini if needed."""
    try:
        return pd.read_parquet(path)
    except Exception:
        if read_all_columns is None:
            raise
        return pd.DataFrame(read_all_columns(str(path)))


def summarize_dataset(label: str, df: pd.DataFrame, file_path: Path, report: list):
    """Append profiling information for a dataset to the report list."""
    size_kb = file_path.stat().st_size / 1024
    report.append(f"\n=== {label} ===")
    report.append(f"file size: {size_kb:.2f} KB")
    report.append(f"rows x cols: {df.shape}")
    report.append(f"columns: {list(df.columns)}")
    report.append("dtypes:")
    report.append(df.dtypes.to_string())
    report.append("null counts:")
    report.append(df.isna().sum().to_string())

    try:
        dup_rows = df.duplicated().sum()
    except TypeError:
        dup_rows = df.astype(str).duplicated().sum()
    report.append(f"duplicate rows: {dup_rows}")

    report.append("distinct values per column:")
    for col in df.columns:
        try:
            report.append(f"  {col}: {df[col].nunique(dropna=True)}")
        except TypeError:
            report.append(f"  {col}: (skipped, unhashable type)")

    report.append("sample records (first 5):")
    report.append(df.head().to_string())

    report.append("numeric min/max:")
    for col in df.select_dtypes(include="number").columns:
        report.append(f"  {col}: min={df[col].min()}, max={df[col].max()}")

    report.append("date-like min/max:")
    for col in df.columns:
        if df[col].dtype == object or pd.api.types.is_string_dtype(df[col]):
            parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
            if len(df) and parsed.notna().mean() > 0.8:
                report.append(f"  {col}: earliest={parsed.min()}, latest={parsed.max()}")

    # Echo last few lines for progress
    print("\n".join(report[-30:]))


def main():
    customers_df = pd.read_csv(RAW_DIR / "customers.csv")
    orders_df = pd.read_json(RAW_DIR / "orders.json")
    products_df = load_products(RAW_DIR / "products.parquet")

    report = []
    summarize_dataset("customers.csv", customers_df, RAW_DIR / "customers.csv", report)
    summarize_dataset("orders.json", orders_df, RAW_DIR / "orders.json", report)
    summarize_dataset("products.parquet", products_df, RAW_DIR / "products.parquet", report)

    output_file = REPORT_DIR / "profile_sources_output.txt"
    output_file.write_text("\n".join(report), encoding="utf-8")
    print(f"\nReport saved to {output_file}")


if __name__ == "__main__":
    main()
