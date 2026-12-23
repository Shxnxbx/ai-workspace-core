"""Offline replay of paired, sequential CLI tasks on a fixed core revision."""
import ast
import json

if __package__:
    from . import focus as f, evaluate as ev, quality_usage as q, source_packet as sp, packet_trial
else:
    import focus as f, evaluate as ev, quality_usage as q, source_packet as sp, packet_trial


revision = "bc7bfd743746b6a9695a173f5986102ddce06f1d"
tasks={
'code':('scripts/context_budget.py',19,26,'Extrae de compare el cálculo de percent_bytes_saved para reutilizarlo con tokens. Devuelve en {"expr":"..."} solo la expresión Python equivalente usando before y after enteros en lugar de a["bytes"] y b["bytes"] y (before - after) en lugar de diff. Conserva exactamente orden de operadores, redondeo y caso cero.'),
'research':('docs/OUTPUT.md',1,17,'Según Procedimiento, ¿qué tipos base se admiten (orden documental), qué sufijo permite null, qué límite de bytes tiene el prompt y qué opción comprueba la huella? Formato {"types":[],"suffix":"","bytes":0,"flag":"","section":""} con título exacto de sección.'),
'audit':('scripts/row_output.py',14,62,'Audita unpack con huella válida. ¿Acepta true para integer, null para text?, ¿acepta un entero de negocio erróneo de tipo correcto y filas con ids invertidos? El segundo caso es text sin sufijo. JSON {"bool_as_int":bool,"null_text":bool,"wrong_integer":bool,"swapped_ids":bool,"function":"nombre"}'),
'worker':('scripts/source_packet.py',8,50,'Como especialista identifica el máximo LIMIT en bytes, si también se limita JSON serializado y la función que comprueba el tamaño serializado. JSON {"limit":entero,"encoded":bool,"function":"nombre"}'),
'lead':('scripts/source_packet.py',8,50,'Como coordinador aplica los límites del especialista. Para fuentes de 8100 bytes cuyo JSON ocupa 8200, ¿se admite el paquete, cuántos bytes excede el límite el JSON y qué función lo rechaza? JSON {"allowed":bool,"excess":entero,"function":"nombre"}')}
expected={'research':dict(types=['text','integer','boolean'],suffix='?',bytes=8192,flag='--check',section='Procedimiento'),'audit':dict(bool_as_int=False,null_text=False,wrong_integer=True,swapped_ids=False,function='unpack'),'worker':dict(limit=8192,encoded=True,function='render'),'lead':dict(allowed=False,excess=8,function='render')}

def match(k, a):
    if k != "code":
        return ev.equal(a, expected[k])
    reference = "round(100*(before-after)/before,2) if before else None"
    return (isinstance(a, dict) and set(a) == {"expr"} and isinstance(a["expr"], str)
            and ast.dump(ast.parse(a["expr"], mode="eval")) == ast.dump(ast.parse(reference, mode="eval")))


def prepare(root, key, variant, worker=None):
    f.require(variant in ("base", "focus"))
    file, start, end, task = tasks[key]
    task = "Sin herramientas ni acciones externas. Devuelve solo JSON. " + task
    scope = f.Scope(revision, file, start, end)
    digest, _ = f.snapshot(root, scope)
    evidence = None
    if key == "lead":
        f.require(worker is not None)
        evidence = f.handoff(root, scope, worker["digest"], worker["answer"],
                             validate=lambda a, s: match("worker", a))
    if variant == "focus":
        opts = f.options(dict(operation="read", source="provided"), [], self_contained=True)
        return f.brief(root, scope, task, evidence=evidence), digest, opts
    prompt = task + "\n" + revision + "\n" + sp.packet(root, [file])
    if evidence:
        prompt += "\nDatos del especialista " + evidence.facts
    return prompt, digest, []


def compare(root, folder):
    seen, report = set(), {}
    for variant in ("base", "focus"):
        worker, stages = None, {}
        for key in tasks:
            prompt, digest, opts = prepare(root, key, variant, worker)
            path = folder / (key + "-" + variant)
            meta = json.loads(path.with_suffix(".meta").read_text("utf8"), object_pairs_hook=q.unique)
            f.require(meta["digest"] == digest and meta["prompt"] == sp.fingerprint(prompt)
                      and meta["opts"] == opts)
            raw = path.with_suffix(".jsonl").read_bytes()
            msg, counts, commands, tid = packet_trial.trace_result(raw, tool_free=True)
            f.require(not commands and tid not in seen)
            seen.add(tid)
            answer = json.loads(msg, object_pairs_hook=q.unique)
            f.require(match(key, answer))
            stages[key] = q.usage(dict(usage=counts, seconds=meta["seconds"]))
            f.require(stages[key]["seconds"] > 0 and stages[key]["output"] > 0)
            if key == "worker":
                worker = dict(answer=answer, digest=digest)
        stages["delegation"] = add([stages.pop("worker"), stages.pop("lead")])
        stages["combined"] = add(list(stages.values()))
        report[variant] = stages
    before, after = report["base"], report["focus"]
    report["total_percent_saved"] = {k: percent(before[k]["total"], after[k]["total"])
                                     for k in before}
    return report


def percent(before, after):
    return round(100 * (before - after) / before, 2) if before else None


def add(items):
    return {k: sum(stage[k] for stage in items) for k in items[0]}


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.root, args.folder), indent=2))
