const assert = require('node:assert/strict');

function featureCases(renderers) {
  return {
    'Last Discovery renders ISO with an explicit input offset'() {
      const value = renderers.last_discovery_at({ last_discovery_at: '2024-07-14T11:21:38.000+02:00' });
      // 11:21 CEST = 05:21 EDT. The feature test allows localized date ordering.
      assert.match(value, /\b0?5:21:38\b/);
      assert.match(value, /\b(?:Jul(?:y)? 14|07-14)\b/);
      assert.match(value, /\b2024\b/);
      assert.match(value, /\b(?:EDT|GMT-4)\b/);
      assert.equal(renderers.last_discovery_at({ last_discovery_at: '' }), 'Invalid DateTime');
    },
    'Next Refresh renders a Date in the local zone'() {
      const value = renderers.next_update_at({ next_update_at: new Date('2024-01-15T13:09:10.000Z') });
      assert.match(value, /\b0?8:09:10\b/);
      assert.match(value, /\b(?:Jan(?:uary)? 15|01-15)\b/);
      assert.match(value, /\b2024\b/);
      assert.match(value, /\b(?:EST|GMT-5)\b/);
      assert.equal(renderers.next_update_at({ next_update_at: 'invalid' }), 'Invalid DateTime');
      assert.equal(renderers.next_update_at({ next_update_at: new Date(NaN) }), 'Invalid DateTime');
    },
  };
}

module.exports = { featureCases };
