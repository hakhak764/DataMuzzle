/**
 * DataMuzzle for OpenCode (V2 plugin API, @opencode/plugin 2.6+).
 *
 * - Before every model request (`session` hooks `context`, `compaction`, `title`, `generate`), every text the model
 *   would read is masked: your messages, tool calls, tool results and earlier answers. Secrets and personal data
 *   become placeholders such as [DM_SECRET_1], the same placeholder for the same value all session long. What is
 *   stored on your machine is not changed; only what goes to the provider is.
 * - Before a tool that writes files runs (`tool` hook `execute.before`), placeholders get their real value back, so
 *   files on disk stay correct. Shell commands only with DATAMUZZLE_RESTORE_SHELL=1.
 *
 * Detection runs in DataMuzzle's Python rules (integrations/agent_cli.py), plain Python 3, no model, no network.
 * If the check cannot run, the request is stopped (fail closed) unless DATAMUZZLE_FAIL_OPEN=1.
 *
 * This file has no runtime imports, so the tests drive it with fakes; server.ts wires it into Plugin.define.
 */
import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'

export type Op = 'mask' | 'restore' | 'drop'
export type Runner = (op: Op, session: string, texts: string[]) => Promise<string[]>

const ROOT = fileURLToPath(new URL('../../', import.meta.url))

/** Runs integrations/agent_cli.py once per batch. */
export function pythonRunner(root = ROOT, python = process.env.DATAMUZZLE_PYTHON || 'python3'): Runner {
  return (op, session, texts) =>
    new Promise((resolve, reject) => {
      const child = spawn(python, ['-I', `${root}integrations/agent_cli.py`], { stdio: ['pipe', 'pipe', 'pipe'] })
      let out = ''
      let err = ''
      child.stdout.setEncoding('utf8').on('data', (d: string) => (out += d))
      child.stderr.setEncoding('utf8').on('data', (d: string) => (err += d))
      child.on('error', reject)
      child.on('close', (code) => {
        if (code !== 0) return reject(new Error(`agent_cli exited ${code}: ${err.trim().slice(0, 300)}`))
        try {
          const parsed = JSON.parse(out) as { texts: string[] }
          if (!Array.isArray(parsed.texts) || parsed.texts.length !== texts.length) throw new Error('bad answer')
          resolve(parsed.texts)
        } catch (e) {
          reject(e)
        }
      })
      child.stdin.end(JSON.stringify({ op, session, texts }))
    })
}

// ---------- walking values ----------

const SKIP_KEYS = new Set(['type', 'id', 'name', 'namespace', 'filePath', 'file_path', 'path', 'mediaType', 'providerExecuted'])

/** Collect (or replace) every string inside a JSON-like value, skipping keys that are never data. */
function walk(value: unknown, fn: (s: string) => string, key?: string): unknown {
  if (typeof value === 'string') return key !== undefined && SKIP_KEYS.has(key) ? value : fn(value)
  if (Array.isArray(value)) return value.map((v) => walk(v, fn, key))
  if (value && typeof value === 'object') {
    const out: Record<string, unknown> = {}
    for (const [k, v] of Object.entries(value)) out[k] = walk(v, fn, k)
    return out
  }
  return value
}

type Part = { type: string; text?: string; input?: unknown; result?: { type: string; value: unknown } }
type Msg = { role?: string; content?: readonly Part[] | string }

/** The strings of one message that the model reads, as a function that rebuilds the message from replacements. */
function maskPart(part: Part, fn: (s: string) => string): Part {
  switch (part.type) {
    case 'text':
      return typeof part.text === 'string' ? { ...part, text: fn(part.text) } : part
    case 'tool-call':
      return { ...part, input: walk(part.input, fn) }
    case 'tool-result':
      return part.result ? { ...part, result: { ...part.result, value: walk(part.result.value, fn) } } : part
    default:
      return part // reasoning (signed by the provider), media, compaction checkpoints: left as they are
  }
}

function mapMessage(m: Msg, fn: (s: string) => string): Msg {
  if (typeof m.content === 'string') return { ...m, content: fn(m.content) }
  if (!Array.isArray(m.content)) return m
  return { ...m, content: m.content.map((p) => maskPart(p, fn)) }
}

// ---------- the plugin's logic ----------

export const WRITE_TOOLS = new Set(['write', 'edit', 'multiedit', 'patch', 'apply_patch', 'notebook_edit'])
export const SHELL_TOOLS = new Set(['bash', 'shell'])

export function createMasker(run: Runner, env: Record<string, string | undefined> = process.env) {
  // Same session, same text, same masked text: the vault is stable, so the answer can be kept.
  const cache = new Map<string, Map<string, string>>()
  const failOpen = env.DATAMUZZLE_FAIL_OPEN === '1'

  async function maskStrings(session: string, texts: string[]): Promise<Map<string, string>> {
    let seen = cache.get(session)
    if (!seen) cache.set(session, (seen = new Map()))
    const todo = [...new Set(texts.filter((t) => t.trim() && !seen!.has(t)))]
    if (todo.length) {
      const masked = await run('mask', session, todo)
      todo.forEach((t, i) => seen!.set(t, masked[i]!))
    }
    return seen
  }

  /** Mask a request's messages in place. */
  async function maskRequest(req: { sessionID: string; messages: Msg[] }): Promise<number> {
    const texts: string[] = []
    for (const m of req.messages) mapMessage(m, (s) => (texts.push(s), s))
    let table: Map<string, string>
    try {
      table = await maskStrings(String(req.sessionID), texts)
    } catch (e) {
      if (failOpen) return 0
      throw new Error(`DataMuzzle could not check this request, so it was not sent (${(e as Error).message}). ` +
        'Check that python3 runs, or set DATAMUZZLE_FAIL_OPEN=1 to send unchecked requests.')
    }
    let changed = 0
    const next = req.messages.map((m) =>
      mapMessage(m, (s) => {
        const r = table.get(s) ?? s
        if (r !== s) changed++
        return r
      }),
    )
    req.messages.splice(0, req.messages.length, ...next)
    return changed
  }

  /** Put real values back into the input of a tool that writes. Returns the input to run with. */
  async function restoreInput(session: string, tool: string, input: unknown): Promise<unknown> {
    const name = tool.toLowerCase()
    const allowed = WRITE_TOOLS.has(name) || (SHELL_TOOLS.has(name) && env.DATAMUZZLE_RESTORE_SHELL === '1')
    if (!allowed) return input
    const texts: string[] = []
    walk(input, (s) => (s.includes('[DM_') && texts.push(s), s))
    if (!texts.length) return input
    const restored = await run('restore', session, texts)
    const table = new Map(texts.map((t, i) => [t, restored[i]!]))
    return walk(input, (s) => table.get(s) ?? s)
  }

  return { maskRequest, restoreInput }
}

// ---------- wiring (the slice of the plugin context we use) ----------

type Registration = { dispose: () => Promise<void> }
export type Ctx = {
  session: { hook: (name: string, cb: (input: never) => Promise<void> | void) => Promise<Registration> }
  tool: { hook: (name: string, cb: (input: never) => Promise<void> | void) => Promise<Registration> }
}

export async function setup(ctx: Ctx, run: Runner = pythonRunner()) {
  const m = createMasker(run)
  const regs: Registration[] = []
  for (const name of ['context', 'compaction', 'title', 'generate']) {
    regs.push(await ctx.session.hook(name, (async (req: { sessionID: string; messages: Msg[] }) => {
      await m.maskRequest(req)
    }) as (input: never) => Promise<void>))
  }
  regs.push(await ctx.tool.hook('execute.before', (async (e: { sessionID: string; tool: string; input: unknown }) => {
    e.input = await m.restoreInput(String(e.sessionID), e.tool, e.input)
  }) as (input: never) => Promise<void>))
  return async () => {
    for (const r of regs) await r.dispose()
  }
}
