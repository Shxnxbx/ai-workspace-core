"""Bounded local monitoring and durable dispatch receipts for chat_tasks."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import time
import uuid

if __package__:
    from . import chat_tasks as tasks
else:
    import chat_tasks as tasks

require = tasks.require


def unique_fields(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON field")
    return dict(pairs)


def parse_reply(raw):
    return json.loads(raw, object_pairs_hook=unique_fields)


def journal(db, task, version, event, ticket=None):
    db.execute("INSERT INTO relay_log(task,version,event,ticket) VALUES(?,?,?,?)",
               (task, version, event, ticket))


def identity(value):
    require(isinstance(value, str) and str(uuid.UUID(value)) == value, "Expected canonical UUID")
    return value


def target(state, route):
    worker, reviewer = route
    require(worker != reviewer and state["destination"] == worker, "Routing mismatch")
    require(reviewer not in state["chats"] and reviewer not in state["contributors"]
            and reviewer != state["owner"], "Reviewer is a contributor")
    if state["status"] == "assigned" or state["action"] == "return":
        return worker
    if state["status"] == "review":
        return reviewer
    return None


def apply_reply(db, lead, s, dest, ticket, turn, reply):
    require(isinstance(reply, dict) and reply.get("ticket") == ticket, "Wrong ticket")
    args = dict(version=s["version"], chat=dest, actor=dest, next="Independent review")
    action = reply.get("action")
    if dest == s["destination"]:
        require(set(reply) == {"ticket", "action", "evidence"} and action == "submit", "Expected submit")
        args.update(actor=s["owner"], revision=turn, evidence=tasks.text(reply["evidence"]))
        if s["status"] == "assigned":
            tasks.change(db, lead, "accept", s["task"], args)
            args["version"] += 1
    else:
        require(set(reply) == {"ticket", "action", "revision", "evidence"}
                and action in ("return", "verify"), "Expected review")
        args.update(revision=reply["revision"], evidence=reply["evidence"],
                    note=reply["evidence"], next="Address review")
    return tasks.change(db, lead, action, s["task"], args)


def operation(path, task, op, **args):
    require(not path.is_symlink() and not path.resolve().is_relative_to(tasks.CORE), "External database required")
    read = op in ("status", "log")
    uri = path.resolve().as_uri() + ("?mode=ro" if read else "?mode=rw")
    with closing(sqlite3.connect(uri, uri=True)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN" if read else "BEGIN IMMEDIATE")
        schema, project, lead = db.execute("SELECT * FROM scope").fetchone()
        require(schema == tasks.SCHEMA and project == hashlib.sha256(str(Path.cwd().resolve()).encode()).hexdigest(),
                "Wrong project or schema")
        s = tasks.latest(db, task)
        version = s["version"]
        if not read:
            require(args.get("version") == version, "Stale version")
        if op == "bind":
            worker, reviewer = identity(args["worker"]), identity(args["reviewer"])
            require(s["status"] == "assigned" and target(s, (worker, reviewer)) == worker, "Not assigned")
            db.execute("CREATE TABLE IF NOT EXISTS routes(task TEXT PRIMARY KEY, worker TEXT, reviewer TEXT, paused INTEGER)")
            db.execute("CREATE TABLE IF NOT EXISTS relay_log(id INTEGER PRIMARY KEY, task TEXT, version INTEGER, "
                       "event TEXT, ticket TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
            db.execute("CREATE TABLE IF NOT EXISTS deliveries(task TEXT, version INTEGER, ticket TEXT UNIQUE, "
                       "dest TEXT, turn TEXT UNIQUE, received INTEGER, started INTEGER, PRIMARY KEY(task,version))")
            db.execute("INSERT INTO routes VALUES(?,?,?,0)", (task, worker, reviewer))
            journal(db, task, version, op)
        row = db.execute("SELECT worker, reviewer, paused FROM routes WHERE task=?", (task,)).fetchone()
        require(row, "No route")
        worker, reviewer, paused = row
        if op == "log":
            return [dict(version=v, event=e, ticket=t, utc=d) for v,e,t,d in db.execute(
                "SELECT version,event,ticket,created FROM relay_log WHERE task=? ORDER BY id", (task,))]
        if op in ("pause", "resume"):
            paused = int(op == "pause")
            db.execute("UPDATE routes SET paused=? WHERE task=?", (paused, task))
            journal(db, task, version, op)
            if paused:
                # Only a reservation that never crossed the send boundary can be released.
                reserved = db.execute("SELECT ticket FROM deliveries WHERE task=? AND started=0", (task,)).fetchone()
                if reserved:
                    db.execute("DELETE FROM deliveries WHERE ticket=? AND started=0", reserved)
                    journal(db, task, version, "released", reserved[0])
        routed = s["destination"] == worker
        dest = target(s, (worker, reviewer)) if routed else None
        delivery = db.execute("SELECT version,ticket,dest,turn,started FROM deliveries "
                              "WHERE task=? AND received=0", (task,)).fetchone()
        state = dict(task=task, version=version, status=s["status"], paused=bool(paused),
                     destination=dest, pending=None, turn=None, routed=routed)
        if delivery:
            prior, ticket, recipient, turn, started = delivery
            state.update(pending="stale" if prior != version or not routed else "sent" if turn else
                         "uncertain" if started else "reserved",
                         ticket=ticket, turn=turn, claimed_version=prior, claimed_destination=recipient)
        if op in ("bind", "status", "pause", "resume"):
            return state
        require(not paused and dest and not tasks.available(db, s), "Not dispatchable")
        if op == "claim":
            require(not delivery, "Pending delivery, never resend blindly")
            ticket = str(uuid.uuid4())
            db.execute("INSERT INTO deliveries VALUES(?,?,?,?,NULL,0,0)", (task, version, ticket, dest))
            journal(db, task, version, op, ticket)
            fields = ("goal", "scope", "criteria", "base", "progress") if dest == worker else (
                "goal", "scope", "criteria", "base", "revision", "evidence")
            return dict(task=task, version=version, ticket=ticket, destination=dest,
                        kind="work" if dest == worker else "review", data={k: s[k] for k in fields})
        require(delivery and prior == version and args.get("ticket") == ticket
                and recipient == dest == args.get("destination"), "Delivery mismatch")
        if op == "begin":
            require(not started, "Send already started")
            db.execute("UPDATE deliveries SET started=1 WHERE ticket=?", (ticket,))
            journal(db, task, version, op, ticket)
            return dict(started=True)
        require(started, "Send not started")
        actual = identity(args["turn"])
        if op == "sent":
            require(not turn, "Turn already registered")
            db.execute("UPDATE deliveries SET turn=? WHERE ticket=?", (actual, ticket))
            journal(db, task, version, op, ticket)
            return dict(sent=True, version=version)
        require(op == "receive" and turn == actual, "Unconfirmed turn")
        updated = apply_reply(db, lead, s, dest, ticket, turn, args["reply"])
        db.execute("UPDATE deliveries SET received=1 WHERE ticket=?", (ticket,))
        journal(db, task, version, op, ticket)
        return dict(version=updated["version"], status=updated["status"])


def watch(path, task, seconds, emit=print):
    require(1 <= seconds <= 3600, "Watch duration must be 1..3600 seconds")
    end = time.monotonic() + seconds
    previous = None
    while time.monotonic() < end:
        state = operation(path, task, "status")
        if state != previous:
            emit(json.dumps(state), flush=True)
            previous = state
        if not state["routed"] or state["paused"] or state["status"] in ("verified", "cancelled", "blocked") or state["pending"] == "stale":
            return
        time.sleep(min(1, max(0, end - time.monotonic())))
    emit(json.dumps({"task": task, "watch": "timeout"}), flush=True)


if __name__ == "__main__":
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("task")
    parser.add_argument("op", choices=("bind", "status", "log", "claim", "begin", "sent", "receive", "pause", "resume", "watch"))
    parser.add_argument("--version", type=int)
    parser.add_argument("--seconds", type=int, default=120)
    for name in ("worker", "reviewer", "ticket", "destination", "turn"):
        parser.add_argument("--" + name)
    args = vars(parser.parse_args())
    try:
        if args["op"] == "watch":
            watch(args["path"], args["task"], args["seconds"])
        else:
            if args["op"] == "receive":
                args["reply"] = parse_reply(sys.stdin.read())
            print(json.dumps(operation(**args)))
    except (ValueError, KeyError, TypeError, sqlite3.Error, OSError) as exc:
        parser.exit(1, f"Relay stopped: {exc}\n")
