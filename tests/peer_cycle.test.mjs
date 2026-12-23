import test from "node:test"
import assert from "node:assert/strict"
import {planPeer, prepareNative, auditNative} from "../scripts/peer_cycle.mjs"

const id = n => "00000000-0000-0000-0000-" + String(n).padStart(12, "0")
const route = {central:id(1), worker:id(2), reviewer:id(3), workspace:"project",
               task:"task-7", contract:"original criteria", limit:1}
const user = {type:"userMessage", content:[{type:"text", text:"authorize task-7"}]}
const view = (who, n) => ({
  thread:{id:who, cwd:route.workspace, hostId:"local", status:{type:"idle"}},
  turn:{id:id(n), status:"completed", items:[]}
})
const request = (sender, action, destination, history=[]) => ({
  sender, action, route, history, body:"evidence", centralTurn:id(10),
  grant:{active:true, userTurn:sender===route.central?id(10):id(9), sender, destination, action,
         workspace:route.workspace, task:route.task, limit:route.limit, contract:route.contract}
})

function fixture(actions=["assign","submit","return","submit","verify"]) {
  const {central,worker,reviewer} = route
  const start = view(central,10)
  start.turn.items.push(user)
  let source = start
  const steps = [], history = []
  for (const [i,action] of actions.entries()) {
    const to = ({assign:worker, submit:reviewer, return:worker, verify:central, block:central})[action]
    const target = to === central ? start : view(to,11+i)
    const args = planPeer(request(source.thread.id,action,to,history))
    const text = "<codex_delegation>\n  <source_thread_id>" + source.thread.id +
      "</source_thread_id>\n  <input>" + args.prompt + "</input>\n</codex_delegation>"
    source.turn.items.push({id:"send"+i,type:"mcpToolCall",server:"codex_app",
      tool:"send_message_to_thread",status:"completed",arguments:args})
    target.turn.items.push({id:"receive"+i,type:"functionCallOutput",namespace:"codex_app",
      name:"send_message_to_thread",output:{text}})
    steps.push({source,target,action})
    history.push(JSON.parse(args.prompt))
    source = target
  }
  return {steps,history}
}

test("structured correction returns to active central turn",()=>{
  const {steps,history}=fixture()
  assert.equal(history[3].revision,2)
  assert.equal(history[3].previous,1)
  const report=auditNative(route,steps)
  assert.equal(report.corrections,1)
  assert.equal(report.terminal,"verify")
  assert.equal(report.receipts.length,5)
  assert.equal(auditNative({...route,contract:undefined},steps).format,"transport-only")
  assert.throws(()=>planPeer(request(route.central,"assign",route.worker,history)))
})

test("every hop passes preflight only against matching history and local grant",()=>{
  const {steps,history}=fixture()
  for (const [i,{source,target,action}] of steps.entries()) {
    const req=request(source.thread.id,action,target.thread.id,history.slice(0,i))
    const current={...source.turn,status:"inProgress",items:source.turn.items.slice(0,1)}
    const turns=[current]
    if(i) {
      turns.push(...steps.slice(0,i).filter(s=>s.source.thread.id===source.thread.id)
        .map(s=>s.source.turn).reverse())
      turns.push({id:id(9),status:"completed",items:[user]})
    }
    const local={thread:source.thread,turns}
    const dest={thread:{...target.thread},turns:[]}
    if(target.thread.id===route.central) {
      dest.thread.status={type:"active"}
      dest.turns=[{...target.turn,status:"inProgress",items:target.turn.items.slice(0,2)}]
    }
    assert.deepEqual(prepareNative(req,local,dest),planPeer(req))
    if(i===4) {
      dest.turns[0].items.push(user)
      assert.throws(()=>prepareNative(req,local,dest))
      dest.turns[0].items.pop()
      dest.turns[0].items.pop()
      assert.throws(()=>prepareNative(req,local,dest))
    }
    if(i===3) {
      const stale=structuredClone(req)
      stale.history[1].revision++
      assert.throws(()=>prepareNative(stale,local,dest))
    }
  }
})

test("grant cannot confer another route or outlive the cycle",()=>{
  const req=request(route.central,"assign",route.worker)
  for(const delta of [{active:false},{sender:route.worker},{action:"submit"},{destination:id(99)},
    {workspace:"foreign"},{task:"other"},{contract:"other"},{limit:3},{userTurn:""}])
    assert.throws(()=>planPeer({...req,grant:{...req.grant,...delta}}))
  assert.throws(()=>planPeer({...req,route:{...route,reviewer:route.worker}}))
  assert.throws(()=>fixture(["assign","submit","return","submit","return"]))
  assert.throws(()=>fixture(["assign","verify"]))
  assert.equal(auditNative(route,fixture(["assign","block"]).steps).terminal,"block")
})

test("transport rejects drift, human intervention, truncation and duplicate calls",()=>{
  for(const mutate of [
    s=>s[1].source.thread.cwd="other", s=>s[2].source.thread.hostId="remote",
    s=>s[1].source.turn.items.push(user), s=>s[0].target.turn.items[0].output.text+="!",
    s=>s[0].source.turn.items[1].status="failed",s=>s[1].target.turn.status="inProgress",
    s=>s[1].target.turn.items.push(s[1].target.turn.items[1]),
    s=>s[1].target.turn.items.reverse(),s=>s[1].target.turn.id=s[0].target.turn.id,
    s=>s[0].source.turn.items.push(s[0].source.turn.items.shift()),
    s=>s[0].source.turn.items.push(user),s=>s[2].action="verify",s=>s.pop()]){
    const {steps}=fixture()
    mutate(steps)
    assert.throws(()=>auditNative(route,steps))
  }
})

test("preflight requires local user turn, matching receipt, idle recipient and unsent turn",()=>{
  const {steps,history}=fixture()
  const req=request(route.worker,"submit",route.reviewer,history.slice(0,1))
  const local={thread:steps[0].target.thread,turns:[
    {id:id(11),status:"inProgress",items:[steps[0].target.turn.items[0]]},
    {id:id(9),status:"completed",items:[user]}]}
  const target={thread:steps[1].target.thread,turns:[]}
  assert.deepEqual(prepareNative(req,local,target),planPeer(req))
  target.thread.status.type="active"
  assert.throws(()=>prepareNative(req,local,target))
  target.thread.status.type="idle"
  local.turns[0].items.push(steps[0].target.turn.items[1])
  assert.throws(()=>prepareNative(req,local,target))
  local.turns[0].items.pop()
  local.turns[1].items=[]
  assert.throws(()=>prepareNative(req,local,target))
})
