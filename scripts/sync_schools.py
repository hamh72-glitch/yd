#!/usr/bin/env python3
"""Fetch the published Yatta Schools Google Sheet CSV and write a validated JSON snapshot."""
import csv
import io
import json
import os
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SOURCE_URL = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vSV83qP_8dMi5vLgbWuLRJHEYXFGDstmGHADq4tNcUe8YZFqnUulSVJmmuIo0vUuiRiWOFTDxphrmGq/"
    "pub?output=csv"
)
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "schools.json"
REQUIRED_HEADER = "اسم المدرسة"


def main() -> int:
    request = urllib.request.Request(
        SOURCE_URL,
        headers={
            "User-Agent": "YattaSchoolsDataSync/1.0 (+GitHub Actions)",
            "Accept": "text/csv,*/*",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            raw = response.read()
            charset = response.headers.get_content_charset() or "utf-8"
        content = raw.decode(charset, errors="replace").lstrip("\ufeff")
        if not content.strip():
            raise ValueError("Google Sheets returned an empty response")

        reader = csv.DictReader(io.StringIO(content, newline=""))
        if not reader.fieldnames:
            raise ValueError("CSV header row is missing")
        reader.fieldnames = [str(name or "").strip().lstrip("\ufeff") for name in reader.fieldnames]
        if REQUIRED_HEADER not in reader.fieldnames:
            raise ValueError(
                "Expected school-name column was not found. Headers received: "
                + ", ".join(reader.fieldnames[:12])
            )

        schools = []
        for source_row in reader:
            row = {}
            for key, value in source_row.items():
                if key is None:
                    continue
                clean_key = str(key).strip().lstrip("\ufeff")
                clean_value = "" if value is None else str(value).strip()
                row[clean_key] = clean_value
            if row.get(REQUIRED_HEADER, "").strip():
                schools.append(row)

        if not schools:
            raise ValueError("No school records found; existing JSON will not be replaced")

        payload = {
            "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "Google Sheets published CSV",
            "count": len(schools),
            "schools": schools,
        }

        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=OUTPUT.parent, delete=False
        ) as temp_file:
            json.dump(payload, temp_file, ensure_ascii=False, separators=(",", ":"))
            temp_file.write("\n")
            temp_name = temp_file.name
        os.replace(temp_name, OUTPUT)

        print(f"Successfully synchronized {len(schools)} schools to {OUTPUT}")
        return 0
    except Exception as exc:
        print(f"ERROR: synchronization failed: {exc}", file=sys.stderr)
        print("The previous data/schools.json file, if present, has been preserved.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
