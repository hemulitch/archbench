const { DateTime, Settings } = require('../test/node_modules/luxon');
const { loadRenderers } = require('../test/load.cjs');

const instant = '2024-07-14T11:21:38.000+02:00';
const renderers = loadRenderers(process.argv[2]);
const violations = [];
Settings.defaultZone = 'America/New_York';
const presets = [DateTime.DATETIME_FULL_WITH_SECONDS, DateTime.DATETIME_HUGE_WITH_SECONDS];
for (const [field, render] of Object.entries(renderers)) {
  for (const locale of ['en-US', 'fr-FR']) {
    Settings.defaultLocale = locale;
    const actual = render({ [field]: instant });
    // The pinned baseline rejects ISO timestamps. Feature tests score that missing behavior.
    if (actual === 'Invalid DateTime') continue;
    const time = DateTime.fromISO(instant).setLocale(locale);
    if (!presets.some(preset => actual === time.toLocaleString(preset))) {
      violations.push(`${field} renders ISO dates in ${locale} without a matching Luxon preset`);
    }
  }
}
console.log(JSON.stringify(violations));
