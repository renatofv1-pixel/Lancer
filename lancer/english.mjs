#!/usr/bin/env node
// Escreve em JSON, como { "chave.pontilhada": "texto" }, todo o inglês do webapp que o português
// precisa cobrir, no texto da interface nova. Funções viram modelos com {0}, {1}.
//   node lancer/english.mjs <cópia montada, com node_modules> <saida.json | - para a saída padrão>
import { mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const [stagedArg, outFile] = process.argv.slice(2)

if (!stagedArg || !outFile) {
  console.error('uso: node lancer/english.mjs <cópia montada> <saida.json>')
  process.exit(2)
}

const staged = resolve(stagedArg)
const { workspaceTool } = await import(pathToFileURL(join(staged, 'scripts/build/frontend-common.mjs')).href)
const { build } = await import(pathToFileURL(workspaceTool(staged, 'apps/desktop', 'esbuild')).href)
const app = join(staged, 'apps/desktop')
const shared = join(staged, 'apps/shared')
const exported = JSON.parse(readFileSync(join(shared, 'package.json'), 'utf8')).exports

const stub = join(app, 'build/lancer-english/stub.cjs')
mkdirSync(join(app, 'build/lancer-english'), { recursive: true })
const pluginDirs = ['hermes-bots', 'kanban'].map(name => join(app, 'src/plugins', name))
const names = new Set(
  pluginDirs
    .flatMap(dir => readdirSync(dir).filter(file => /\.tsx?$/.test(file)).map(file => readFileSync(join(dir, file), 'utf8')))
    .flatMap(text => [...text.matchAll(/import (?:type )?\{([^}]*)\} from '@hermes\/plugin-sdk'/g)])
    .flatMap(match => match[1].split(',').map(name => name.trim().replace(/^type /, '').split(' as ')[0]))
    .filter(Boolean)
)
writeFileSync(
  stub,
  'const any = new Proxy(function () {}, { apply: () => any, construct: () => any, get: (_, k) => (k === Symbol.toPrimitive ? () => "" : any) })\n' +
    [...names].map(name => `exports.${name} = any\n`).join('')
)

async function load(entry) {
  const dir = join(app, 'build/lancer-english')
  const file = join(dir, `${entry.replaceAll(/[./]+/g, '-')}.mjs`)
  mkdirSync(dir, { recursive: true })
  await build({
    entryPoints: [join(app, 'src/i18n', entry)],
    bundle: true,
    format: 'esm',
    platform: 'node',
    target: 'node22',
    jsx: 'automatic',
    alias: {
      // Só os textos interessam: o kit de plugins traria o app inteiro.
      '@hermes/plugin-sdk': stub,
      ...Object.fromEntries(
        Object.entries(exported)
          .filter(([path]) => path !== '.')
          .map(([path, target]) => [`@hermes/shared/${path.slice(2)}`, join(shared, target)])
      ),
      '@hermes/shared/translucency': join(shared, 'src/translucency.ts'),
      '@hermes/shared': join(shared, 'src/index.ts'),
      '@': join(app, 'src')
    },
    loader: { '.css': 'empty', '.svg': 'empty', '.png': 'empty', '.woff2': 'empty', '.avif': 'empty' },
    logLevel: 'silent',
    outfile: file
  })

  try {
    return await import(pathToFileURL(file).href)
  } finally {
    rmSync(file, { force: true })
  }
}

const isRecord = value => typeof value === 'object' && value !== null && !Array.isArray(value)

const lists = {}

function flatten(tree, prefix, out) {
  for (const [key, value] of Object.entries(tree)) {
    const path = prefix ? `${prefix}.${key}` : key

    if (Array.isArray(value)) {
      // Listas de frases: o pacote plano do upstream não as expressa; vão no grupo `extra`, por índice.
      flatten({ ...value }, path, lists)
    } else if (isRecord(value)) {
      flatten(value, path, out)
    } else if (typeof value === 'string') {
      out[path] = value
    } else if (typeof value === 'function') {
      try {
        out[path] = String(value('{0}', '{1}', '{2}', '{3}', '{4}'))
      } catch {
        // Espera um objeto ou uma lista: sem modelo posicional possível.
        out[path] = `[função] ${value.toString()}`
      }
    }
  }

  return out
}

const { en } = await load('en.ts')
const { enRedesign } = await load('redesign/en.ts')
const { redesignCopyEnglish } = await load('redesign-copy-keys.ts')

const classic = flatten(en, '', {})
const redesign = flatten(enRedesign, '', {})
const copy = flatten(redesignCopyEnglish(), 'redesign', {})
// Módulos internos com catálogo próprio: agentes (hermes-bots) e quadro de tarefas (kanban).
const { BOTS_LOCALES } = await load('../plugins/hermes-bots/i18n.ts')
const { BOTS_REDESIGN_WORDING } = await load('../plugins/hermes-bots/redesign-wording.ts')
const { KANBAN_LOCALES } = await load('../plugins/kanban/i18n.ts')
const extra = {
  ...flatten(BOTS_LOCALES.en, 'hermes-bots', {}),
  ...flatten(BOTS_REDESIGN_WORDING.en, 'hermes-bots', {}),
  ...flatten(KANBAN_LOCALES.en, 'kanban', {})
}
// As listas dos módulos caem junto com as do app; todas têm a chave completa.
const groups = { classic, copy, redesign, extra: { ...lists, ...extra } }
const text = JSON.stringify(groups, null, 1)

if (outFile === '-') {
  process.stdout.write(text)
} else {
  writeFileSync(outFile, text)
}

console.error(Object.entries(groups).map(([name, keys]) => `${name}: ${Object.keys(keys).length}`).join(', '))
