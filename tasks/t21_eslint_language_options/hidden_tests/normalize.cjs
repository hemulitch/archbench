const assert = require("node:assert/strict");
const { join } = require("node:path");

module.exports = function runFeatures(workspace) {
    const { Config } = require(join(workspace, "lib/config/config.js"));
    const jsLanguage = require(join(workspace, "lib/languages/js"));

    function jsOptions(options) {
        return new Config({
            language: "example/js",
            plugins: { example: { languages: { js: jsLanguage } } },
            languageOptions: options
        }).languageOptions;
    }

    const tests = {
        "exposes an ECMAScript year when finalizing config"() {
            assert.equal(jsOptions({ ecmaVersion: 6 }).ecmaVersion, 2015);
        },
        "passes source type to Espree and disables global return in modules"() {
            const options = jsOptions({
                sourceType: "module",
                parserOptions: { ecmaFeatures: { globalReturn: true } }
            });
            assert.equal(options.parserOptions.sourceType, "module");
            assert.equal(options.parserOptions.ecmaFeatures.globalReturn, false);
        },
        "stores the return value of the language hook after validating options"() {
            const actions = [];
            const language = {
                defaultLanguageOptions: { radix: 10 },
                validateLanguageOptions(options) {
                    actions.push("validate");
                    assert.equal(options.radix, 16);
                },
                normalizeLanguageOptions(options) {
                    actions.push("normalize");
                    return { ...options, uppercaseDigits: true };
                }
            };
            const config = new Config({
                language: "example/numbers",
                plugins: { example: { languages: { numbers: language } } },
                languageOptions: { radix: 16 }
            });
            assert.deepEqual(actions, ["validate", "normalize"]);
            assert.deepEqual(config.languageOptions, { radix: 16, uppercaseDigits: true });
        }
    };

    return Object.fromEntries(Object.entries(tests).map(([name, run]) => {
        try {
            run();
            return [name, true];
        } catch {
            return [name, false];
        }
    }));
};
