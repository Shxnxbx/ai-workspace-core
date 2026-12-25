// No I/O. Inputs from the local operator are distinct from received messages.
const check = ok => { if (!ok) throw new Error("Stop and reconcile the native thread history") }
const valid = s => typeof s === "string" && s.trim().length > 0
const id = s => valid(s) && /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(s)
const roles = ["central", "worker", "reviewer"]

function validate(route) {
  check(route.compact === undefined || typeof route.compact === "boolean")
  check(valid(route.task) && /^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(route.task))
  check(valid(route.workspace) && roles.every(k => id(route[k])))
  check(new Set(roles.map(k => route[k])).size === 3)
  check(Number.isInteger(route.limit) && route.limit >= 0 && route.limit <= 3)
}

function next(route, state, action) {
  const {actor, revision} = state
  const destination = {
    central: {assign: "worker"},
    worker: {submit: "reviewer", block: "central"},
    reviewer: {return: "worker", verify: "central", block: "central"}
  }
  check(typeof action === "string" && roles.includes(actor) && Object.hasOwn(destination[actor], action))
  check(action !== "return" || revision <= route.limit)
  const to = destination[actor][action]
  return {actor: to === "central" ? null : to, revision: revision + Number(action === "return"),
          from: route[actor], to: route[to]}
}

// A recipient first receives the literal contract. References are scoped to
// the single reconciled assignment, never to an external document or URL.
function contractFor(route, action, revision) {
  if (!route.compact || action === "assign" || (action === "submit" && revision === 1))
    return route.contract
  return {assign: route.task}
}

function advance(route, state, message) {
  check(Object.keys(message).sort().join(",") === "action,body,contract,from,previous,revision,task,to")
  check(message.task === route.task && JSON.stringify(message.contract) ===
    JSON.stringify(contractFor(route, message.action, state.revision)))
  check(message.revision === state.revision && message.previous === state.previous)
  check(valid(message.body) && typeof message.action === "string")
  const step = next(route, state, message.action)
  check(message.from === step.from && message.to === step.to)
  return {...step, previous: message.action === "submit" ? message.revision : state.previous}
}

// History must be reconciled in order against native receipts before each decision.
export function planPeer({route, history, sender, grant, action, body}) {
  validate(route)
  check(valid(route.contract) && Array.isArray(history) && history.length < 3 + 2 * route.limit)
  let state = {actor: "central", revision: 1, previous: null}
  for (const event of history) state = advance(route, state, event)
  check(state.actor && sender === route[state.actor])
  const step = next(route, state, action)
  check(grant?.active === true && grant.task === route.task && grant.sender === sender)
  check(grant.destination === step.to && grant.action === action && grant.workspace === route.workspace)
  check(grant.limit === route.limit && grant.contract === route.contract && id(grant.userTurn))
  check(!route.compact || grant.compact === true)
  const message = {task: route.task, contract: contractFor(route, action, state.revision), revision: state.revision,
                   previous: state.previous, from: sender, to: step.to, action, body}
  advance(route, state, message)
  return {threadId: step.to, prompt: JSON.stringify(message)}
}

// Local preflight: the invoking chat must still interpret the user's actual permission.
// Snapshots are newest first. Never send, retry or infer consent from incoming data.
export function prepareNative(request, local, destination) {
  const plan = planPeer(request)
  const {route, sender, grant, history} = request
  for (const [view, threadId] of [[local, sender], [destination, plan.threadId]]) {
    check(view.thread.id === threadId && view.thread.hostId === "local" &&
          view.thread.cwd === route.workspace)
  }
  const centralReturn = plan.threadId === route.central &&
    destination.turns[0]?.id === request.centralTurn &&
    id(request.centralTurn) && destination.turns[0].status === "inProgress"
  if (centralReturn) {
    const origin = unique(destination.turns[0].items, outgoing)
    checkInitiation(destination.turns[0], origin)
    check(origin.status === "completed" && origin.arguments.threadId === route.worker &&
      origin.arguments.prompt === JSON.stringify(history[0]))
    check(!destination.turns[0].items.some(incoming))
  }
  check(destination.thread.status.type === "idle" || centralReturn)
  const current = local.turns[0]
  check(id(current.id) && current.status === "inProgress" && !current.items.some(outgoing))
  const pos = local.turns.findIndex(t => t.id === grant.userTurn)
  check(pos >= 0)
  const permission = unique(local.turns[pos].items, x => x.type === "userMessage")
  check(permission.content.some(part => part.type === "text" && valid(part.text) &&
    part.text.split(/[^A-Za-z0-9_-]+/).includes(route.task)))
  check(!local.turns.slice(0, pos).some(t => t.items.some(x => x.type === "userMessage")))
  if (!history.length) {
    check(pos === 0 && current.id === request.centralTurn && !current.items.some(incoming))
  } else {
    check(pos > 0 && local.turns[pos].status === "completed")
    const last = history.at(-1)
    check(unique(current.items, incoming).output?.text === envelope(last.from, JSON.stringify(last)))
  }
  const prior = local.turns.slice(1, pos + 1).flatMap(t => t.items.filter(outgoing))
  const expected = history.filter(m => m.from === sender).reverse()
  check(prior.length === expected.length && prior.every((call, i) =>
    call.status === "completed" && call.arguments.threadId === expected[i].to &&
    call.arguments.prompt === JSON.stringify(expected[i])))
  return plan
}

const incoming = x => x.type === "functionCallOutput" && x.namespace === "codex_app"
  && x.name === "send_message_to_thread"
const outgoing = x => x.type === "mcpToolCall" && x.server === "codex_app"
  && x.tool === "send_message_to_thread"
const envelope = (from, text) => "<codex_delegation>\n  <source_thread_id>" + from +
  "</source_thread_id>\n  <input>" + text + "</input>\n</codex_delegation>"
function unique(items, predicate) {
  const found = items.filter(predicate)
  check(found.length === 1)
  return found[0]
}
function checkInitiation(turn, sent) {
  const user = unique(turn.items, x => x.type === "userMessage")
  check(turn.items.indexOf(user) < turn.items.indexOf(sent))
}

// Audit completed turns only. No sending authority is derived from a historical record.
// Each step is an operator-labelled edge with the complete original and receiving turns.
export function auditNative(route, steps) {
  validate(route)
  check(!route.compact || valid(route.contract))
  check(Array.isArray(steps) && steps.length >= 2 && steps.length <= 3 + 2 * route.limit)
  const receipts = [], used = new Set()
  let state = {actor: "central", revision: 1, previous: null}
  let last, initial
  for (const {action, source, target} of steps) {
    check(typeof action === "string")
    const step = next(route, state, action)
    for (const [view, threadId] of [[source, step.from], [target, step.to]]) {
      check(view.thread.id === threadId && view.thread.hostId === "local" &&
            view.thread.cwd === route.workspace && view.turn.status === "completed" &&
            id(view.turn.id) && !view.turn.error && Array.isArray(view.turn.items))
    }
    const a = source.turn, b = target.turn
    if (!initial) {
      initial = a.id
    } else {
      check(a.id === last.turn.id && JSON.stringify(a.items) === JSON.stringify(last.turn.items))
    }
    const sent = unique(a.items, outgoing)
    if (!last) checkInitiation(a, sent)
    const received = unique(b.items, incoming)
    check(sent.status === "completed" && sent.arguments.threadId === step.to)
    check((sent.arguments.hostId ?? "local") === "local")
    const text = sent.arguments.prompt
    check(valid(text) && text.split(/[^A-Za-z0-9_-]+/).includes(route.task))
    check(received.output?.text === envelope(step.from, text))
    if (last) check(a.items.indexOf(unique(a.items, incoming)) < a.items.indexOf(sent))
    if (b.id === initial) {
      check(step.to === route.central && JSON.stringify(b.items) === JSON.stringify(steps[0].source.turn.items))
      check(b.items.indexOf(unique(b.items, outgoing)) < b.items.indexOf(received))
    } else {
      check(!b.items.some(x => x.type === "userMessage"))
      if (step.to === route.central) check(!b.items.some(outgoing))
    }
    for (const key of [sent.id, received.id, b.id]) {
      check(valid(key) && !used.has(key))
      used.add(key)
    }
    if (route.contract !== undefined) {
      check(valid(route.contract))
      const packet = JSON.parse(text)
      check(JSON.stringify(packet) === text && packet.action === action)
      state = advance(route, state, packet)
    } else state = step
    receipts.push({action, from: step.from, to: step.to, call: sent.id,
                   origin: a.id, receipt: received.id, destination: b.id})
    last = target
  }
  check(state.actor === null)
  return {receipts, corrections: state.revision - 1, terminal: receipts.at(-1).action,
          format: route.contract === undefined ? "transport-only" : "structured"}
}
