import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { join } from "node:path"
import { pathToFileURL } from "node:url"
import { cases } from "../hidden_tests/weekend.mjs"

const workspace = process.argv[2]
const module = pathToFileURL(join(workspace, "src/addBusinessDays/index.js")).href
const upstreamPath = join(workspace, "src/addBusinessDays/test.js")
const existing = {}
const feature = {}

function run(results, name, test) {
  try {
    test.call({})
    results[name] = true
  } catch (error) {
    console.error(name, error)
    results[name] = false
  }
}

globalThis.describe = (_name, collect) => collect()
globalThis.it = (name, test) => run(existing, name, test)

const original = readFileSync(upstreamPath, "utf8")
const adapted = original
  .replace("import assert from 'power-assert'", "import assert from 'node:assert/strict'")
  .replace("import addBusinessDays from '.'", `import addBusinessDays from ${JSON.stringify(module)}`)

await import("data:text/javascript," + encodeURIComponent(adapted))
const { default: addBusinessDays } = await import(module)

for (const [name, start, days, expected] of cases) {
  run(feature, name, () => {
    const result = addBusinessDays(new Date(2019, 7, start, 13, 30), days)
    assert.deepEqual(result, new Date(2019, 7, expected, 13, 30))
  })
}

console.log(JSON.stringify({ existing, feature }))
