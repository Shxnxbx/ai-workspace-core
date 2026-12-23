"""Optional lossless transport for repeated, typed, read-only JSON records."""
import argparse
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import source_packet, quality_usage
else:
    import source_packet, quality_usage


TYPES = {"text": str, "integer": int, "boolean": bool}


def require(ok):
    if not ok:
        raise ValueError("Invalid row contract or response")


def build(root, spec):
    require(isinstance(spec, dict) and set(spec) == {"task", "files", "ids", "columns"})
    task, files, ids, columns = (spec[k] for k in ("task", "files", "ids", "columns"))
    require(isinstance(task, str) and task.strip())
    require(isinstance(files, list) and files and all(isinstance(f, str) and f for f in files))
    require(isinstance(ids, list) and len(ids) >= 2 and
            all(isinstance(i, str) and i.strip() for i in ids) and len(set(ids)) == len(ids))
    require(isinstance(columns, list) and columns)
    seen = {"id"}
    for col in columns:
        require(isinstance(col, list) and len(col) == 2 and all(isinstance(v, str) for v in col))
        name, kind = col
        require(re.fullmatch("[a-z][a-z0-9_]*", name) and name not in seen
                and kind.removesuffix("?") in TYPES)
        seen.add(name)
    body = source_packet.packet(root, files)
    schema = json.dumps([["id", "text"], *columns], ensure_ascii=False)
    prompt = (task + "\nSolo lectura, sin herramientas. Devuelve solo JSON compacto, una matriz "
              "de filas sin cabecera, una por id en el orden indicado. Columnas en orden "
              "(? admite null) " + schema + ". Identificadores " +
              json.dumps(ids, ensure_ascii=False) + "\n" + body)
    require(len(prompt.encode()) <= source_packet.LIMIT)
    return prompt


def unpack(root, spec, fingerprint, response):
    source_packet.check(build(root, spec), fingerprint)
    rows = json.loads(response, object_pairs_hook=quality_usage.unique)
    require(isinstance(rows, list) and len(rows) == len(spec["ids"]))
    result = []
    for key, row in zip(spec["ids"], rows):
        require(isinstance(row, list) and len(row) == len(spec["columns"]) + 1 and row[0] == key)
        record = {"id": key}
        for (name, kind), value in zip(spec["columns"], row[1:]):
            require((value is None and kind.endswith("?")) or
                    type(value) is TYPES[kind.removesuffix("?")])
            if isinstance(value, str):
                value.encode("utf-8")
            record[name] = value
        result.append(record)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--check")
    args = parser.parse_args()
    try:
        spec = json.loads(args.manifest.read_text(encoding="utf-8-sig"), object_pairs_hook=quality_usage.unique)
        if args.check is None:
            prompt = build(Path.cwd(), spec)
            result = dict(prompt=prompt, fingerprint=source_packet.fingerprint(prompt))
        else:
            result = unpack(Path.cwd(), spec, args.check, sys.stdin.buffer.read().decode("utf-8-sig"))
        print(json.dumps(result, allow_nan=False))
    except (ValueError, TypeError, OSError, RuntimeError):
        sys.exit("Rejected. Recheck sources and contract or request full records.")
