from __future__ import annotations

import os
import time
from pathlib import Path
import requests

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "change-me-admin-key")


def main() -> None:
    health = requests.get(f"{BASE_URL}/health", timeout=10)
    health.raise_for_status()
    print("health:", health.json())

    sample_path = Path(__file__).with_name("sample_knowledge.md")
    with sample_path.open("rb") as fh:
        upload = requests.post(
            f"{BASE_URL}/api/v1/documents",
            headers={"x-admin-api-key": ADMIN_API_KEY},
            files={"file": ("sample_knowledge.md", fh, "text/markdown")},
            data={"title": "Demo Store Policy"},
            timeout=30,
        )
    upload.raise_for_status()
    doc = upload.json()
    print("uploaded:", doc["id"], doc["status"])

    for _ in range(30):
        docs = requests.get(f"{BASE_URL}/api/v1/documents", headers={"x-admin-api-key": ADMIN_API_KEY}, timeout=10)
        docs.raise_for_status()
        found = next((item for item in docs.json() if item["id"] == doc["id"]), None)
        if found and found["status"] == "ready":
            print("ready:", found["chunk_count"], "chunks")
            break
        if found and found["status"] == "failed":
            raise RuntimeError(found.get("error"))
        time.sleep(2)
    else:
        raise TimeoutError("Document ingestion did not finish in time")

    chat = requests.post(
        f"{BASE_URL}/api/v1/chat",
        json={"message": "What is the refund policy for damaged items?"},
        timeout=60,
    )
    chat.raise_for_status()
    print("answer:", chat.json()["answer"])
    print("sources:", len(chat.json()["sources"]))


if __name__ == "__main__":
    main()
