import { Plugin } from "@opencode/plugin"
import { spawn } from "node:child_process"
import { mkdirSync, realpathSync, rmSync, writeFileSync } from "node:fs"
import { homedir, tmpdir } from "node:os"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const here = realpathSync(dirname(fileURLToPath(import.meta.url)))
const root = process.env.DRIFT_DETECTOR_ROOT || join(here, "..")
const data = process.env.DD_DATA_ROOT || join(homedir(), ".local/share/opencode/drift-detector")
const db = join(data, "drift.db")

function spawnOk(cmd, args, opts, timeout) {
  return new Promise((resolve) => {
    const child = spawn(cmd, args, opts)
    let out = ""
    const timer = setTimeout(() => {
      child.kill("SIGTERM")
      resolve("")
    }, timeout)
    if (child.stdout) {
      child.stdout.on("data", (chunk) => {
        out += chunk
      })
    }
    child.on("close", (code) => {
      clearTimeout(timer)
      resolve(code === 0 ? out.trim() : "")
    })
    child.on("error", () => {
      clearTimeout(timer)
      resolve("")
    })
  })
}

export default Plugin.define({
  id: "drift-detector",
  async setup(ctx) {
    mkdirSync(data, { recursive: true })
    let stop = false
    const nudged = new Map()
    const loop = (async () => {
      const events = ctx.event.subscribe({
        types: ["session.created", "session.text.ended"],
      })
      for await (const event of events) {
        if (stop) break
        try {
          const sid = event.data && event.data.sessionID
          if (!sid) continue
          if (event.type === "session.created") {
            const child = spawn("bash", [join(root, "hooks/session-init.sh")], {
              stdio: ["pipe", "ignore", "ignore"],
              env: {
                ...process.env,
                CLAUDE_PLUGIN_ROOT: root,
                CLAUDE_PLUGIN_DATA: data,
              },
            })
            child.stdin.end(JSON.stringify({ session_id: sid }))
            child.on("error", () => {})
            continue
          }
          if (event.type !== "session.text.ended") continue
          const text = event.data.text || ""
          if (!text.trim()) continue
          const file = join(tmpdir(), `drift-${sid}.txt`)
          writeFileSync(file, text)
          const out = await spawnOk(
            "python3",
            [
              join(root, "scripts/score.py"),
              "--text-file",
              file,
              "--session",
              sid,
              "--db",
              db,
              "--schema",
              join(root, "scripts/schema.sql"),
              "--profile-json",
              join(root, "profiles/caveman.json"),
              "--emit-detail",
            ],
            { stdio: ["ignore", "pipe", "ignore"] },
            8000,
          )
          rmSync(file, { force: true })
          let verdict = ""
          const second = out.split("\n")[1]
          if (second) {
            try {
              verdict = JSON.parse(second).verdict || ""
            } catch {
              verdict = ""
            }
          }
          const key = "drift-detector"
          if (verdict === "drift" && nudged.get(sid) !== "drift") {
            await ctx.session.instructions.entry.put({
              sessionID: sid,
              key,
              value:
                "The last reply left the output contract. Make the next one shorter. Do not mention this reminder.",
            })
            nudged.set(sid, "drift")
          } else if (verdict && verdict !== "drift" && nudged.get(sid) === "drift") {
            await ctx.session.instructions.entry.remove({ sessionID: sid, key })
            nudged.set(sid, "ok")
          }
        } catch {
          // A scoring failure must not break the session.
        }
      }
    })()
    void loop
    return () => {
      stop = true
    }
  },
})
