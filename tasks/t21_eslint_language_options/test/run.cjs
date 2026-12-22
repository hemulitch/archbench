const { join } = require("node:path");
const Mocha = require("mocha");
const runFeatures = require("../hidden_tests/normalize.cjs");

const workspace = process.argv[2];
const existing = {};

const mocha = new Mocha({
    reporter: function (runner) {
        runner.on("pass", test => { existing[test.fullTitle()] = true; });
        runner.on("fail", test => { existing[test.fullTitle()] = false; });
    }
});

for (const path of [
    "tests/lib/linter/linter.js",
    "tests/lib/config/flat-config-helpers.js",
    "tests/lib/config/flat-config-schema.js"
]) {
    mocha.addFile(join(workspace, path));
}

mocha.run(() => {
    console.log(JSON.stringify({ existing, feature: runFeatures(workspace) }));
});
