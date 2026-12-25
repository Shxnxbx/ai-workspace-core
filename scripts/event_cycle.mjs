import {auditNative} from "./peer_cycle.mjs"

function requireValid(value) {
  if (!value) throw new Error("Invalid event evidence")
}
const count = n => Number.isSafeInteger(n) && n >= 0
const fields = ["input_tokens","cached_input_tokens","output_tokens"]
function sum(rows) {
  const result = Object.fromEntries(fields.map(k => [k, rows.reduce((a,b)=>a+b[k],0)]))
  result.total = result.input_tokens + result.output_tokens
  result.uncachedInput = result.input_tokens - result.cached_input_tokens
  requireValid(Object.values(result).every(count))
  return result
}

// Only the completed message path. Require a separate reading for every distinct turn.
export function eventReport(route, steps, usage=[]) {
  const audit = auditNative(route, steps)
  requireValid(audit.format === "structured" && Array.isArray(usage))
  const first = steps[0].source.turn, last = steps.at(-1).target.turn
  const views = [steps[0].source, ...steps.map(s=>s.target)]
  for (let i=1;i<steps.length;i++) {
    const a=steps[i].source.turn, b=steps[i-1].target.turn
    requireValid(a.startedAt===b.startedAt && a.completedAt===b.completedAt)
  }
  const turns = new Map()
  for (const {thread,turn} of views) {
    if (turns.has(turn.id)) {
      requireValid(turn === last && turn.id === first.id && thread.id === route.central &&
        turn.startedAt === first.startedAt && turn.completedAt === first.completedAt)
    } else turns.set(turn.id,{thread,turn})
  }
  const metrics = new Map()
  for (const row of usage) {
    requireValid(turns.get(row.turnId)?.thread.id === row.threadId &&
      turns.has(row.turnId) && !metrics.has(row.turnId) &&
      fields.every(k=>count(row[k])) && row.cached_input_tokens <= row.input_tokens)
    metrics.set(row.turnId,row)
  }
  const roles = {}
  for (const role of ["central","worker","reviewer"]) {
    const own = [...turns.values()].filter(v=>v.thread.id === route[role]).map(v=>v.turn)
    const tools = own.flatMap(t=>t.items.filter(i=>i.type==="mcpToolCall").map(i=>i.tool))
    const rows = own.map(t=>metrics.get(t.id)).filter(Boolean)
    roles[role] = {turns:own.length, reads:tools.filter(t=>t==="read_thread").length,
      listings:tools.filter(t=>t==="list_threads").length,
      waits:tools.filter(t=>t==="wait_threads").length,
      tokens:own.length && rows.length===own.length ? sum(rows) : null}
  }
  const separate = first.id !== last.id
  const gap = separate && count(first.completedAt) && count(last.startedAt)
    ? last.startedAt-first.completedAt : null
  requireValid(gap===null || gap>=0)
  const activeAfterSend = steps.flatMap(({source:{turn}},i)=>{
    const sent = turn.items.findIndex(item=>item.id===audit.receipts[i].call &&
      item.type==="mcpToolCall" && item.tool==="send_message_to_thread")
    requireValid(sent>=0)
    return turn.items.slice(sent+1).some(item=>
      /ToolCall|Execution|fileChange|webSearch|functionCall$|^toolCall/i.test(item.type))
      ? [turn.id] : []
  })
  return {audit, roles, separate, centralGapSeconds:gap, activeAfterSend,
    turns:turns.size, measured:metrics.size,
    tokens:metrics.size===turns.size ? sum(usage) : null}
}

// One instance per trusted source/topic. A dispatch suggestion never authorizes a send.
export function signalGate(topic, owner) {
  requireValid([topic,owner].every(s=>typeof s==="string" && s.trim()))
  let previous, blocked=false
  return event=>{
    if (blocked) return null
    if (!event || event.topic!==topic || !count(event.sequence) ||
        typeof event.state!=="string" || !event.state.trim() || event.fresh!==true ||
        (previous && event.sequence!==previous.sequence+1 &&
         !(event.sequence===previous.sequence && event.state===previous.state))) {
      blocked=true
      return {action:"block",topic,owner}
    }
    const changed = previous?.state!==event.state
    previous={sequence:event.sequence,state:event.state}
    return changed ? {action:"evaluate",topic,owner,...previous} : null
  }
}
