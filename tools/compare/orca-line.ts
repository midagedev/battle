// Orca's own way to a terminal of another machine, for ALSO= of tools/remote-speed.py: its ssh2 connection, its multiplexer and its terminal
// provider at this end, and its relay with node-pty at the other. Only this file is ours. Nothing of its window is in it: what a key costs
// between the keyboard and `write`, and between `onData` and the screen, isn't measured here. The credit for output is given back at once,
// which is the best that Orca can do; the app waits until its terminal has parsed it.
//
// Bundled by esbuild in a copy of Orca's repository, with esbuild, ssh2, node-pty and jsonc-parser of its lockfile beside it: see
// docs/ref/remote-speed.md. Its relay gets a home of its own, as it writes hooks for agents there.
import { spawn } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync } from 'node:fs'
import { createInterface } from 'node:readline'
import { Client } from 'ssh2'
import { SshPtyProvider } from './src/main/providers/ssh-pty-provider'
import { SshChannelMultiplexer } from './src/main/ssh/ssh-channel-multiplexer'
import { openSshPtyConsumerSession } from './src/main/ssh/ssh-pty-consumer-session'
import { waitForSentinel } from './src/main/ssh/ssh-relay-deploy-helpers'
import { DEFAULT_PTY_SOURCE_WINDOW_SU } from './src/shared/pty-source-credit-contract'

const [relay, host, port, key, count] = process.argv.slice(2)
const home = `${process.env.BENCH}/orca${process.pid}`
const sock = `${home}/r.sock`
const secret = `${home}/secret`
const env = { PATH: '/usr/bin:/bin', HOME: home, SHELL: '/bin/zsh', TERM: 'xterm-256color', LANG: 'en_US.UTF-8' }

async function main(): Promise<void> {
  mkdirSync(home, { recursive: true, mode: 0o700 })
  const daemon = spawn(process.execPath, [`${relay}/relay.js`, '--detached', '--grace-time', '5', '--sock-path', sock, '--credential-file', secret, '--log-file', `${home}/log`], { env, stdio: 'ignore', cwd: relay })
  const over = (): never => { daemon.kill(); process.exit(0) }
  process.on('SIGTERM', over)
  for (let i = 0; i < 200 && !(existsSync(sock) && existsSync(secret)); i++) await new Promise((r) => setTimeout(r, 50))
  const client = new Client()
  await new Promise<void>((resolve, reject) => {
    client.on('ready', resolve).on('error', reject)
    client.connect({ host, port: Number(port), username: process.env.USER, privateKey: readFileSync(key), keepaliveInterval: 15_000 })
  })
  const command = `cd ${relay} && env HOME=${home} ${process.execPath} relay.js --connect --sock-path ${sock} --credential-file ${secret}`
  const channel = await new Promise<any>((resolve, reject) => client.exec(command, (e, it) => (e ? reject(e) : resolve(it))))
  const mux = new SshChannelMultiplexer(await waitForSentinel(channel))
  const version = readFileSync(`${relay}/.version`, 'utf8').trim()
  await openSshPtyConsumerSession(mux, { clientInstanceId: crypto.randomUUID(), expectedServerBuildId: version, outputFlowControl: { requestedWindowSu: DEFAULT_PTY_SOURCE_WINDOW_SU } })
  const provider = new SshPtyProvider('bench', mux)
  let first = ''
  let had = ''
  let wanted: string | null = null
  let seen: (() => void) | null = null
  provider.onData((it) => {
    if (it.source) {
      const { clientGeneration, ownerGeneration, deliveryToken, sourceEndSu, relayPtyId } = it.source
      mux.notify('pty.ackData', { acknowledgements: [{ id: relayPtyId, clientGeneration, ownerGeneration, deliveryToken, creditedEndSu: sourceEndSu }] })
    }
    if (it.id !== first || wanted === null) return
    had = had.slice(-16) + it.data
    if (had.includes(wanted)) { wanted = null; seen?.() }
  })
  const all: string[] = []
  for (let i = 0; i < Number(count); i++) {
    const { id } = await provider.spawn({ cols: 120, rows: 40, cwd: home, env: { PS1: '> ' }, shellOverride: '/bin/zsh' } as never)
    all.push(id)
    if (i === 0) first = id
    await new Promise((r) => setTimeout(r, 300))
    provider.write(id, "exec env PS1='> ' TERM=xterm-256color /bin/zsh -f\r")
  }
  await new Promise((r) => setTimeout(r, 1500))
  console.log(0)
  const text = (hex: string): string => Buffer.from(hex, 'hex').toString()
  for await (const line of createInterface({ input: process.stdin })) {
    const [word, what, until] = line.split(' ')
    if (word === 'others') for (const id of all.slice(1)) provider.write(id, text(what))
    if (word === 'type') provider.write(first, text(what))
    if (word !== 'until') { console.log(0); continue }
    had = ''
    wanted = text(until)
    const begun = performance.now()
    let late: NodeJS.Timeout | undefined
    const took = await new Promise<number>((resolve) => {
      seen = () => resolve(performance.now() - begun)
      late = setTimeout(() => resolve(Infinity), 8000)
      provider.write(first, text(what))
    })
    clearTimeout(late)
    wanted = null
    console.log(took === Infinity ? 'inf' : took)
  }
  over()
}

void main().catch((e) => { console.error(e); process.exit(1) })
