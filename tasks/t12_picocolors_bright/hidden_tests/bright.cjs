const assert = require("node:assert/strict")
const { readFileSync } = require("node:fs")
const path = require("node:path")

const [workspace, test] = process.argv.slice(2)
const metadata = require(path.join(workspace, "package.json"))
const node = require(path.join(workspace, metadata.main))
const names = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
const foreground = names.map(name => name + "Bright")
const background = names.map(name => "bg" + name[0].toUpperCase() + name.slice(1) + "Bright")
const text = "sample"

const cases = {
  foreground() {
    foreground.forEach((name, offset) => {
      assert.equal(node[name](text), `\x1b[${90 + offset}m${text}\x1b[39m`)
    })
  },
  background() {
    const enabled = node.createColors(true)
    background.forEach((name, offset) => {
      assert.equal(enabled[name](text), `\x1b[${100 + offset}m${text}\x1b[49m`)
    })
  },
  nesting() {
    const enabled = node.createColors(true)
    assert.equal(
      enabled.redBright(`start ${enabled.blueBright(text)} end`),
      "\x1b[91mstart \x1b[94msample\x1b[91m end\x1b[39m",
    )
  },
  disabled() {
    const disabled = node.createColors(false)
    for (const name of foreground.concat(background)) {
      assert.equal(disabled[name](42), "42")
    }
  },
  browser() {
    const browserEntry = typeof metadata.browser === "string" ? metadata.browser : metadata.browser[metadata.main]
    const browser = require(path.join(workspace, browserEntry))
    for (const formatterSet of [browser, browser.createColors(true)]) {
      assert.equal(formatterSet.isColorSupported, false)
      for (const name of foreground.concat(background)) {
        assert.equal(formatterSet[name](42), "42")
      }
    }
  },
  types() {
    const declaration = readFileSync(path.join(workspace, "types.ts"), "utf8")
    for (const name of foreground.concat(background)) {
      assert.match(declaration, new RegExp(`\\b${name}\\s*:`))
    }
  },
}

cases[test]()
