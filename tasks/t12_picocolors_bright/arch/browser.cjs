const fs = require("node:fs")
const path = require("node:path")
const { createRequire } = require("node:module")
const vm = require("node:vm")

const workspace = fs.realpathSync(process.argv[2])
const metadata = JSON.parse(fs.readFileSync(path.join(workspace, "package.json"), "utf8"))
const browserEntry = typeof metadata.browser === "string" ? metadata.browser : metadata.browser?.[metadata.main]
const modules = new Map()
const context = vm.createContext({})

class RuntimeDependency extends Error {}

function load(filename) {
  const resolved = fs.realpathSync(filename)
  if (!resolved.startsWith(workspace + path.sep)) {
    throw new RuntimeDependency(`Browser entry imports outside the project: ${filename}`)
  }
  if (modules.has(resolved)) {
    return modules.get(resolved).exports
  }
  const module = { exports: {} }
  modules.set(resolved, module)
  if (path.extname(resolved) === ".json") {
    module.exports = JSON.parse(fs.readFileSync(resolved, "utf8"))
    return module.exports
  }
  const resolve = createRequire(resolved).resolve
  const requireLocal = name => {
    if (!name.startsWith("./") && !name.startsWith("../")) {
      throw new RuntimeDependency(`Browser entry imports non-local module: ${name}`)
    }
    return load(resolve(name))
  }
  const source = fs.readFileSync(resolved, "utf8")
  const factory = vm.compileFunction(source, ["module", "exports", "require"], {
    filename: resolved,
    parsingContext: context,
  })
  factory(module, module.exports, requireLocal)
  return module.exports
}

const violations = []
if (!browserEntry) {
  violations.push("No browser entry is declared")
} else {
  try {
    const browser = load(path.join(workspace, browserEntry))
    if (browser.red("sample") !== "sample" || browser.createColors().red("sample") !== "sample") {
      violations.push("The browser entry does not provide plain-text formatters")
    }
  } catch (error) {
    if (error instanceof RuntimeDependency) {
      violations.push(error.message)
    } else if (error.name === "ReferenceError" && /\b(process|Buffer|global|__dirname|__filename) is not defined/.test(error.message)) {
      violations.push(`Browser entry needs a Node global: ${error.message}`)
    } else {
      throw error
    }
  }
}
console.log(JSON.stringify(violations))
