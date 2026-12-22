"""Compare UTF-8 byte size of explicitly selected context files; no token estimates."""
import argparse
import json
from pathlib import Path

def measure(paths):
    unique = {}
    for value in paths:
        path = Path(value).expanduser().resolve(strict=True)
        if path in unique:
            continue
        if not path.is_file():
            raise ValueError(f"Not a file: {path}")
        data = path.read_bytes()
        data.decode("utf-8", errors="strict")
        unique[path] = len(data)
    return {"files": len(unique), "bytes": sum(unique.values())}

def compare(before, after):
    a, b = measure(before), measure(after)
    diff = a["bytes"] - b["bytes"]
    return {
        "before": a, "after": b, "bytes_saved": diff,
        "percent_bytes_saved": round(100 * diff / a["bytes"], 2) if a["bytes"] else None,
        "scope": "distinct explicitly provided files; not token consumption",
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", action="append", required=True, type=Path)
    parser.add_argument("--after", action="append", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.before, args.after), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
