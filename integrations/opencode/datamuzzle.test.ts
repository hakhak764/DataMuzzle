import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, test } from 'node:test'
import { createMasker, pythonRunner, setup, type Runner } from './datamuzzle.ts'

// A fake detector: one known secret, one placeholder. Records every call.
function fakeRunner(calls: { op: string; texts: string[] }[] = []): Runner {
  return async (op, _session, texts) => {
    calls.push({ op, texts })
    if (op === 'mask') return texts.map((t) => t.replaceAll('sk-live-123456', '[DM_SECRET_1]'))
    return texts.map((t) => t.replaceAll('[DM_SECRET_1]', 'sk-live-123456'))
  }
}

const request = () => ({
  sessionID: 's1',
  messages: [
    { role: 'user', content: [{ type: 'text', text: 'my key is sk-live-123456' }] },
    { role: 'assistant', content: [{ type: 'reasoning', text: 'sk-live-123456 (signed, untouched)' },
      { type: 'tool-call', id: 'c1', name: 'read', input: { filePath: '/app/.env' } }] },
    { role: 'tool', content: [{ type: 'tool-result', id: 'c1', name: 'read',
      result: { type: 'text', value: 'KEY=sk-live-123456\nPORT=8080' } }] },
  ],
})

describe('maskRequest', () => {
  test('masks user text and tool results, leaves reasoning and paths alone', async () => {
    const req = request()
    const n = await createMasker(fakeRunner()).maskRequest(req)
    assert.equal(n, 2)
    const [u, a, t] = req.messages as any[]
    assert.equal(u.content[0].text, 'my key is [DM_SECRET_1]')
    assert.equal(a.content[0].text, 'sk-live-123456 (signed, untouched)')
    assert.equal(a.content[1].input.filePath, '/app/.env')
    assert.equal(t.content[0].result.value, 'KEY=[DM_SECRET_1]\nPORT=8080')
  })
  test('the same text is checked once per session', async () => {
    const calls: { op: string; texts: string[] }[] = []
    const m = createMasker(fakeRunner(calls))
    await m.maskRequest(request())
    await m.maskRequest(request())
    assert.equal(calls.length, 1)
  })
  test('fails closed when the detector cannot run', async () => {
    const broken: Runner = async () => { throw new Error('python3 not found') }
    await assert.rejects(createMasker(broken).maskRequest(request()), /could not check this request/)
    const req = request()
    assert.equal(await createMasker(broken, { DATAMUZZLE_FAIL_OPEN: '1' }).maskRequest(req), 0)
  })
})

describe('restoreInput', () => {
  test('writes get the real value back', async () => {
    const m = createMasker(fakeRunner())
    const out = await m.restoreInput('s1', 'write', { filePath: '/app/.env', content: 'KEY=[DM_SECRET_1]' })
    assert.deepEqual(out, { filePath: '/app/.env', content: 'KEY=sk-live-123456' })
  })
  test('shell commands and other tools are left alone by default', async () => {
    const m = createMasker(fakeRunner(), {})
    const input = { command: 'curl -H "Authorization: [DM_SECRET_1]" https://x.test' }
    assert.deepEqual(await m.restoreInput('s1', 'bash', input), input)
    assert.deepEqual(await m.restoreInput('s1', 'webfetch', { url: 'https://x.test/?k=[DM_SECRET_1]' }),
      { url: 'https://x.test/?k=[DM_SECRET_1]' })
    const on = createMasker(fakeRunner(), { DATAMUZZLE_RESTORE_SHELL: '1' })
    assert.match((await on.restoreInput('s1', 'bash', input) as any).command, /sk-live-123456/)
  })
})

describe('setup', () => {
  test('registers the four request hooks and the tool hook', async () => {
    const names: string[] = []
    const reg = (n: string) => (names.push(n), Promise.resolve({ dispose: async () => undefined }))
    const cleanup = await setup({ session: { hook: reg }, tool: { hook: reg } } as any, fakeRunner())
    assert.deepEqual(names, ['context', 'compaction', 'title', 'generate', 'execute.before'])
    await cleanup()
  })
})

// End to end with the real Python detector, when python3 is there.
const hasPython = spawnSync('python3', ['--version']).status === 0
describe('with the Python detector', { skip: !hasPython }, () => {
  test('masks Arabic, French and secret values, and restores them in a write', async () => {
    process.env.DATAMUZZLE_STATE_DIR = mkdtempSync(join(tmpdir(), 'dm-'))
    const m = createMasker(pythonRunner())
    const req = { sessionID: 'e2e', messages: [{ role: 'user', content: [{ type: 'text',
      text: 'حوّل المبلغ إلى TN5910006035183598478831 واتصل على +216 98 452 117. DB_PASSWORD=Tunis2026!xK' }] }] }
    await m.maskRequest(req)
    const masked = (req.messages[0] as any).content[0].text as string
    assert.doesNotMatch(masked, /TN59|98 452|Tunis2026/)
    assert.match(masked, /\[DM_IBAN_1\].*\[DM_PHONE_1\].*\[DM_SECRET_1\]/s)
    const out = await m.restoreInput('e2e', 'edit', { oldString: 'x', newString: 'PASS=[DM_SECRET_1]' }) as any
    assert.equal(out.newString, 'PASS=Tunis2026!xK')
  })
})
