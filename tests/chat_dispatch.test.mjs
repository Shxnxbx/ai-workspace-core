import test from "node:test"
import assert from "node:assert/strict"
import {coordinate} from "../scripts/chat_dispatch.mjs"
import {localRun} from "../scripts/chat_local.mjs"

function setup() {
  const state = {version: 2, status: "assigned", destination: "w"}
  const log = []
  const args = {
    worker: "w", reviewer: "r", workspace: "project", expectedVersion: 2,
    relay: async (op, data) => {
      log.push(op)
      if (op === "status") return {...state}
      if (op === "claim") {
        state.pending = "reserved"
        state.ticket = "ticket" + state.version
        return {...state, kind: state.version === 2 ? "work" : "review", data: {revision: "t2"}}
      }
      if (op === "begin") {
        state.pending = "uncertain"
        return {started:true}
      }
      if (op === "sent") Object.assign(state, {pending: "sent", turn: data.turn})
      if (op === "receive") {
        assert.equal(data.reply.ticket, state.ticket)
        state.pending = null
        state.turn = null
        state.destination = "r"
        state.version = state.version === 2 ? 4 : 5
        state.status = state.version === 4 ? "review" : "verified"
        return {...state}
      }
    },
    read: async id => ({
      thread: {id, hostId: "local", cwd: "project", status: {type: "idle"}},
      turns: [{id: "other", items: []}, {id: state.turn, status: "completed", items: [{
        type: "agentMessage", phase: "final_answer",
        text: JSON.stringify({ticket:state.ticket, action:id === "w" ? "submit" : "verify"})
      }]}]
    }),
    send: async id => {
      log.push("send:" + id)
      return {threadId:id, turnId:"t" + state.version}
    },
    sleep: async () => { throw Error("unexpected wait") }
  }
  return {state, log, args}
}

test("matches the exact turn and respects the send budget", async () => {
  const {args, log} = setup()
  const receipts = await coordinate(args)
  assert.deepEqual(receipts.map(r => r.turn), ["t2","t4"])
  assert.deepEqual(log.filter(x => x.startsWith("send:")), ["send:w","send:r"])
  assert.equal((await coordinate({...setup().args, maxTurns:1})).length, 1)
})

test("pending, stale, paused or wrong route cannot send", async () => {
  for (const change of [{pending:"sent"}, {pending:"uncertain"}, {paused:true},
                        {version:3}, {destination:"other"}]) {
    const {state, args, log} = setup()
    Object.assign(state, change)
    await assert.rejects(coordinate(args))
    assert.deepEqual(log, ["status"])
  }
})

test("rejects foreign workspace and busy recipient before claim", async () => {
  for (const change of [{cwd:"elsewhere"}, {id:"foreign"}, {hostId:"remote"}, {status:{type:"active"}}]) {
    const {args, log} = setup()
    const original = args.read
    args.read = async id => {
      const row = await original(id)
      Object.assign(row.thread, change)
      return row
    }
    await assert.rejects(coordinate(args))
    assert.deepEqual(log, ["status"])
  }
})

test("uncertain send stops and does not retry", async () => {
  const {args, state} = setup()
  let calls = 0
  args.send = async () => { calls++; throw Error("lost receipt") }
  await assert.rejects(coordinate(args))
  assert.equal(state.pending, "uncertain")
  await assert.rejects(coordinate(args))
  assert.equal(calls, 1)
})

test("deadline expiring during begin prevents sending", async t => {
  const {args, state, log} = setup()
  let now = 0
  t.mock.method(Date, "now", () => now)
  const relay = args.relay
  args.relay = async (op, data) => {
    const result = await relay(op, data)
    if (op === "begin") now = 200
    return result
  }
  await assert.rejects(coordinate({...args, timeoutMs:100}), /Stopped before send/)
  assert.equal(state.pending, "uncertain")
  assert.ok(!log.some(item => item.startsWith("send:")))
})

test("ignores another turn and stops on malformed output", async () => {
  for (const wrong of [true,false]) {
    const {args, log} = setup()
    const original = args.read
    args.read = async id => {
      const row = await original(id)
      if (wrong) row.turns[1].id = "foreign"
      else row.turns[1].items[0].text = "bad JSON"
      return row
    }
    await assert.rejects(coordinate(args))
    assert.ok(!log.includes("receive"))
  }
})

test("transport rejects shell metacharacters outside quoted data", async () => {
  let calls = 0
  const tools = {exec_command: async () => {calls++}}
  const probe = ({relay}) => relay("status", {})
  const options = {database:"C:/private/board.db", script:"C:/scripts/relay.py", task:"t"}
  for (const bad of [{database:"C:/x' ; echo test"}, {task:"x;echo"}, {script:"relative"}]) {
    await assert.rejects(localRun(tools, probe, {...options, ...bad}))
  }
  assert.equal(calls, 0)
})

test("duplicate actions including escaped keys never reach receive", async () => {
  for (const raw of ['{"action":"return","action":"verify"}',
                     '{"action":"return","\\u0061ction":"verify"}',
                     '{"action":null,"action":"verify"}']) {
    const {args, log} = setup()
    const original = args.read
    args.read = async id => {
      const row = await original(id)
      row.turns[1].items[0].text = raw
      return row
    }
    await assert.rejects(coordinate(args), /Ambiguous/)
    assert.ok(!log.includes("receive"))
  }
})
