"""Project-local task coordination. No messaging, authorization or agent execution."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3

SCHEMA = "chat-tasks/1"
ACTIONS = ("init", "new", "list", "handoff", "history", "assign", "accept",
           "block", "resume", "submit", "return", "verify", "cancel")
CORE = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,79}", value),
            "Use a lowercase identifier, 1 to 80 characters")
    return value


def text(value):
    require(isinstance(value, str) and 0 < len(value.strip()) <= 1500, "Missing or oversized text")
    return value.strip()


def latest(db, task):
    row = db.execute("SELECT snapshot FROM events WHERE task=? ORDER BY version DESC LIMIT 1",
                     (label(task),)).fetchone()
    require(row, "Unknown task")
    return json.loads(row[0])


def available(db, state):
    return [dep for dep in state["depends"] if latest(db, dep)["status"] != "verified"]


def initialize(path, scope):
    # Exclusive creation also protects existing unrelated databases.
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE scope(schema_id TEXT, project TEXT, coordinator TEXT)")
        db.execute("INSERT INTO scope VALUES(?,?,?)", (SCHEMA, scope[0], scope[1]))
        db.execute("CREATE TABLE events(task TEXT, version INTEGER, snapshot TEXT, PRIMARY KEY(task,version))")
    return {"schema": SCHEMA, "coordinator": scope[1]}


def change(db, coordinator, action, task, args):
    actor = label(args.get("actor"))
    chat = label(args.get("chat"))
    if action == "new":
        require(actor == coordinator, "Coordinator required")
        deps = list(dict.fromkeys(args.get("depends") or []))
        for dep in deps:
            require(latest(db, dep)["status"] != "cancelled", "Cancelled dependency")
        s = dict(task=label(task), version=0, status="open", goal=text(args.get("goal")),
                 criteria=text(args.get("criteria")), scope=text(args.get("scope")),
                 base=text(args.get("base")), depends=deps, owner=None, destination=None,
                 contributors=[], chats=[], revision=None, evidence=None, progress=None)
    else:
        s = latest(db, task)
        require(s["version"] == args.get("version"), "Stale version, reload handoff")
        status = s["status"]
        require(status not in ("verified", "cancelled"), "Terminal task, create a follow-up")
        owner = actor == s["owner"] and chat == s["destination"]
        if action == "assign":
            require(actor == coordinator and status in ("open", "assigned", "blocked"),
                    "Coordinator required, block active work before reassignment")
            require(not available(db, s), "Unverified dependency")
            s.update(owner=label(args.get("owner")), destination=label(args.get("to")), status="assigned")
        elif action == "accept":
            require(owner and status == "assigned", "Expected assigned recipient")
            s["status"] = "active"
            for key, value in (("contributors", actor), ("chats", chat)):
                if value not in s[key]:
                    s[key].append(value)
        elif action in ("block", "resume"):
            require(owner and status == ("active" if action == "block" else "blocked"),
                    "Only current recipient may pause or resume active work")
            s.update(progress=text(args.get("note")), status="blocked" if action == "block" else "active")
        elif action == "submit":
            require(owner and status == "active", "Active recipient required")
            s.update(status="review", progress=None, revision=text(args.get("revision")),
                     evidence=text(args.get("evidence")))
        elif action in ("verify", "return"):
            require(status == "review" and actor not in s["contributors"] and chat not in s["chats"],
                    "Independent reviewer and separate chat required")
            require(text(args.get("revision")) == s["revision"], "Review revision mismatch")
            if action == "verify":
                s.update(status="verified", review=text(args.get("evidence")))
            else:
                s.update(status="active", progress=text(args.get("note")), revision=None, evidence=None)
        elif action == "cancel":
            require(actor == coordinator, "Coordinator required")
            require(not db.execute("SELECT 1 FROM events e WHERE version=(SELECT max(version) "
                                   "FROM events WHERE task=e.task) AND json_extract(snapshot,'$.status') "
                                   "!= 'cancelled' AND EXISTS (SELECT 1 FROM json_each(snapshot,'$.depends') "
                                   "WHERE value=?)", (task,)).fetchone(), "Cancel dependents first")
            s.update(status="cancelled", progress=text(args.get("note")))
        else:
            raise ValueError("Unknown action")
    s.update(version=s["version"] + 1, action=action, actor=actor, chat=chat,
             time=datetime.now(timezone.utc).isoformat(), next=text(args.get("next")) if
             s["status"] not in ("verified", "cancelled") else None)
    db.execute("INSERT INTO events VALUES(?,?,?)", (task, s["version"], json.dumps(s)))
    return s


def run(path, action, task=None, **args):
    project = Path.cwd().resolve()
    previous = args.get("if_unchanged")
    if args.get("fingerprint"):
        require(action == "handoff", "Only handoff supports fingerprints")
    if previous is not None:
        require(action == "handoff" and re.fullmatch("[a-f0-9]{64}", previous),
                "Expected a handoff fingerprint")
    require(not path.is_symlink() and not path.resolve().is_relative_to(CORE),
            "Use a dedicated local file outside the core")
    path = path.resolve()
    scope = hashlib.sha256(str(project).encode()).hexdigest()
    if action == "init":
        return initialize(path, (scope, label(args.get("actor"))))
    read = action in ("list", "history", "handoff")
    with closing(sqlite3.connect(path.as_uri() + ("?mode=ro" if read else "?mode=rw"), uri=True)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN" if read else "BEGIN IMMEDIATE")
        schema, project_id, coordinator = db.execute("SELECT * FROM scope").fetchone()
        require(schema == SCHEMA and project_id == scope, "Wrong project or schema")
        if action == "list":
            results = []
            for (key,) in db.execute("SELECT DISTINCT task FROM events ORDER BY task"):
                s = latest(db, key)
                if not args.get("chat") or args["chat"] in (s["destination"], s["chat"]):
                    results.append({k: s[k] for k in ("task", "version", "goal", "status", "owner",
                                                     "destination", "next")} | {"waiting": available(db, s)})
            return results
        if action == "history":
            latest(db, task)
            return [json.loads(row[0]) for row in db.execute(
                "SELECT snapshot FROM events WHERE task=? ORDER BY version", (task,))]
        if action == "handoff":
            s = latest(db, task)
            result = s | {"waiting": available(db, s), "coordinator": coordinator}
            if previous is None and not args.get("fingerprint"):
                return result
            data = json.dumps([scope, result], sort_keys=True, separators=(",", ":")).encode()
            digest = hashlib.sha256(data).hexdigest()
            if previous == digest:
                return {"task": task, "version": s["version"], "unchanged": True}
            return result | {"fingerprint": digest}
        return change(db, coordinator, action, task, args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("task", nargs="?")
    for option in ("actor", "chat", "goal", "criteria", "scope", "base", "owner", "to", "note",
                   "revision", "evidence", "next"):
        parser.add_argument("--" + option)
    parser.add_argument("--version", type=int)
    parser.add_argument("--fingerprint", action="store_true")
    parser.add_argument("--if-unchanged")
    parser.add_argument("--depends", action="append")
    try:
        # ASCII escapes keep the receipt printable even on legacy Windows pipes.
        print(json.dumps(run(**vars(parser.parse_args())), ensure_ascii=True, indent=2))
    except (ValueError, sqlite3.Error, OSError, TypeError) as error:
        parser.exit(1, f"{error}\n")
