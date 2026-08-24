import json
from datetime import datetime, timezone

import requests

# API endpoint (switch to local fallback if needed)
API_ENDPOINT = "https://jsonplaceholder.typicode.com/posts"
OUTPUT_FILE = "data/raw/api_snapshot.json"


def fetch_data():
    """Retrieve JSON payload from the API endpoint."""
    resp = requests.get(API_ENDPOINT, timeout=20)
    resp.raise_for_status()

    print(f"HTTP status: {resp.status_code}")
    print(f"Content-Type: {resp.headers.get('Content-Type')}")

    return resp.json()


def inspect_payload(payload):
    """Print summary details about the payload."""
    if isinstance(payload, list):
        print(f"Top-level type: list")
        print(f"Record count: {len(payload)}")
        sample = payload[0] if payload else None
    else:
        print("Top-level type: object/dict")
        print("Record count: not applicable")
        sample = payload

    print("Sample record:")
    print(json.dumps(sample, indent=2, ensure_ascii=False))


def save_snapshot(payload):
    """Write payload to disk and log retrieval time."""
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    timestamp = datetime.now(timezone.utc).isoformat()
    print(f"retrieved_at_utc: {timestamp}")
    print(f"Snapshot saved to {OUTPUT_FILE}")
    print("--> Copy the retrieved_at_utc value into docs/source_inventory.md")


def main():
    data = fetch_data()
    inspect_payload(data)
    save_snapshot(data)


if __name__ == "__main__":
    main()
