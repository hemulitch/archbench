const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { Settings } = require('luxon');
const { loadRenderers, pluginPath, transpile } = require('./load.cjs');
const { featureCases } = require('../hidden_tests/dates.cjs');

const workspace = process.argv[2];
const existing = {};
const feature = {};
function run(results, name, test) {
  try {
    test();
    results[name] = true;
  } catch (error) {
    console.error(name, error);
    results[name] = false;
  }
}

// The pinned plugin.test.ts consists of one synchronous Jest export assertion.
require.extensions['.ts'] = (module, filename) => {
  module._compile(transpile(fs.readFileSync(filename, 'utf8'), filename), filename);
};
global.describe = (_name, collect) => collect();
global.it = (name, test) => run(existing, name, test);
global.expect = value => ({ toBeDefined: () => assert.notEqual(value, undefined) });
require(path.join(workspace, pluginPath, 'plugin.test.ts'));

Settings.defaultLocale = 'en-US';
Settings.defaultZone = 'America/New_York';
const renderers = loadRenderers(workspace);
for (const [name, test] of Object.entries(featureCases(renderers))) run(feature, name, test);
console.log(JSON.stringify({ existing, feature }));
