export async function localRun(tools, coordinate, {database, script, task, ...route}) {
  // Local Windows adapter. Paths and routes are supplied by the operator, never by the message.
  const path = value => {
    if (!/^[a-z]:[\\/]/i.test(value) || /[\r\n\0']/.test(value)) throw new Error("Invalid absolute path")
    return "'" + value + "'"
  }
  if (!/^[a-z0-9][a-z0-9_.-]{0,79}$/.test(task)) throw new Error("Invalid task")
  const relay = async (op, args) => {
    if (!["status", "claim", "begin", "sent", "receive"].includes(op)) throw new Error("Forbidden operation")
    const fields = ["version", "destination", "ticket", "turn"]
    const flags = fields.filter(k => Object.hasOwn(args, k)).map(k => {
      if (!/^[a-f0-9-]+$/.test(String(args[k]))) throw new Error("Invalid identifier")
      return "--" + k + " " + args[k]
    })
    // Only ASCII JSON crosses PowerShell's native stdin pipe.
    const input = op === "receive" ? "'" + JSON.stringify(args.reply).replace(/[^ -~]|'/g,
      c => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")) + "' | " : ""
    const cmd = input + "python -X utf8 -B " + path(script) + " " + path(database) +
      " " + task + " " + op + " " + flags.join(" ")
    const result = await tools.exec_command({cmd, workdir: route.workspace, login: false, max_output_tokens: 12000})
    if (result.exit_code !== 0) throw new Error("Local relay failed: " + op)
    return JSON.parse(result.output)
  }
  const parse = r => {
    if (r.isError) throw new Error("Thread service error")
    return JSON.parse(r.content[0].text)
  }
  return coordinate({...route, relay, sleep: ms => new Promise(resolve => setTimeout(resolve, ms)),
    read: async threadId => parse(await tools.mcp__codex_app__read_thread({
      threadId, hostId: "local", includeOutputs: false, turnLimit: 2, maxOutputCharsPerItem: 10000})),
    send: async (threadId, prompt) => parse(await tools.mcp__codex_app__send_message_to_thread({
      threadId, hostId: "local", prompt}))
  })
}
