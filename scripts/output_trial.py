"""Synthetic output trial. Only local generation and scoring, no model invocation."""
import json

if __package__:
    from . import evaluate, packet_trial, quality_usage, row_output, source_packet
else:
    import evaluate, packet_trial, quality_usage, row_output, source_packet


MODES = ("direct", "packet", "rows")
CASES = ("inventory", "control")
DATA = """id,producto,existencias,reservadas,sector
A,té,17,5,norte
B,café,4,4,
C,arroz,10,3,sur
D,pan,12,8,este
E,leche,0,0,oeste
F,sal,7,2,
G,azúcar,20,4,sur
H,harina,15,12,norte"""
COLUMNS = [["producto", "text"], ["unidades_disponibles", "integer"],
           ["requiere_reposicion", "boolean"], ["sector", "text?"]]
TASK = ("Sin herramientas. Por cada fila en orden calcula unidades_disponibles (existencias menos "
        "reservadas) y requiere_reposicion (true si disponibles < 5). Conserva id, producto y sector "
        "(null si vacío).")
SPEC = dict(task=TASK, files=["stock.csv"], ids=list("ABCDEFGH"), columns=COLUMNS)
FULL = TASK + " Devuelve solo JSON compacto, una lista de objetos con esos cinco campos."
CONTROL = 'Sin herramientas. Devuelve solo JSON compacto {"producto":valor} para el id G.'


def expected(case):
    if case == "control":
        return {"producto": "azúcar"}
    quality_usage.require(case == "inventory")
    records = []
    for line in DATA.splitlines()[1:]:
        key, product, stock, reserved, zone = line.split(",")
        left = int(stock) - int(reserved)
        records.append(dict(id=key, producto=product, unidades_disponibles=left,
                            requiere_reposicion=left < 5, sector=zone or None))
    return records


def prompt(root, case, mode):
    quality_usage.require(mode in MODES and case in CASES)
    quality_usage.require((root / "stock.csv").read_bytes() == DATA.encode())
    if mode == "rows" and case == "inventory":
        return row_output.build(root, SPEC)
    source = "stock.csv\n" + DATA if mode == "direct" else source_packet.packet(root, SPEC["files"])
    return (CONTROL if case == "control" else FULL) + "\n" + source


def score(root, case, mode, fingerprint, raw, seen):
    source_packet.check(prompt(root, case, mode), fingerprint)
    message, counts, commands, tid = packet_trial.trace_result(raw, tool_free=True)
    quality_usage.require(not commands and tid not in seen)
    if mode == "rows" and case == "inventory":
        answer = row_output.unpack(root, SPEC, fingerprint, message)
    else:
        answer = json.loads(message, object_pairs_hook=quality_usage.unique)
    quality_usage.require(evaluate.equal(answer, expected(case)))
    usage = quality_usage.usage(dict(usage=counts, seconds=0))
    del usage["seconds"]
    seen.add(tid)
    return usage


def compare(folder):
    """Replay two counterbalanced rounds. Runner settings must be verified separately."""
    seen, totals = set(), {}
    for mode in MODES:
        totals[mode] = {}
        for case in CASES:
            runs = []
            for n in (1, 2):
                root = folder / f"{n}-{case}-{mode}"
                runs.append(score(root, case, mode, root.with_suffix(".fp").read_text("ascii"),
                                  root.with_suffix(".jsonl").read_bytes(), seen))
            totals[mode][case] = {k: sum(r[k] for r in runs) for k in runs[0]}
        totals[mode]["combined"] = {k: sum(totals[mode][c][k] for c in CASES) for k in runs[0]}
    return totals


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(compare(parser.parse_args().folder), indent=2))
