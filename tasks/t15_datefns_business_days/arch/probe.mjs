import { join } from "node:path"
import { pathToFileURL } from "node:url"

const target = pathToFileURL(join(process.argv[2], "src/addBusinessDays/index.js")).href
const { default: addBusinessDays } = await import(target)
const violations = []

for (const day of [16, 17, 18]) {
  for (const amount of [-10, -5, -1, 0, 1, 5, 10]) {
    const original = new Date(2019, 7, day, 13, 30)
    const before = original.getTime()
    const result = addBusinessDays(original, amount)
    if (original.getTime() !== before || result === original) {
      violations.push(`addBusinessDays reused the caller's Date (August ${day}, amount ${amount})`)
    }
  }
}

console.log(JSON.stringify(violations))
