const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { parse } = require("../test/node_modules/espree");
const { KEYS, getKeys } = require("../test/node_modules/eslint-visitor-keys");

const file = "lib/config/config.js";
const tree = parse(readFileSync(join(process.argv[2], file), "utf8"), {
    ecmaVersion: "latest",
    sourceType: "commonjs"
});
const jsOptions = new Set(["ecmaVersion", "sourceType", "globalReturn"]);
const violations = new Set();

function visit(node) {
    if (!node || typeof node.type !== "string") {
        return;
    }
    if (node.type === "MemberExpression" || node.type === "Property") {
        const key = node.type === "Property" ? node.key : node.property;
        const name = node.computed ? key.value : (key.name ?? key.value);
        if (jsOptions.has(name)) {
            violations.add(`${file} handles JavaScript option ${name}`);
        }
    }
    if (node.type === "CallExpression" && node.callee.name === "require") {
        const name = node.arguments[0]?.value;
        if (typeof name === "string" && /^(?:espree(?:\/|$))|(?:\/languages\/js|\/conf\/ecma-version)(?:[/.]|$)/.test(name)) {
            violations.add(`${file} imports JavaScript-specific module ${name}`);
        }
    }
    for (const key of KEYS[node.type] ?? getKeys(node)) {
        const children = node[key];
        if (Array.isArray(children)) {
            children.forEach(visit);
        } else {
            visit(children);
        }
    }
}

visit(tree);
console.log(JSON.stringify([...violations]));
