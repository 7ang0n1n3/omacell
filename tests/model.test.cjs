const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const model = require('../Model.js');
assert.equal(model.empty().phase, 'loading');
assert.throws(() => model.parse('oops'));
assert.throws(() => model.parse('{}'));
assert.throws(() => model.parse('x'.repeat(65537)));
assert.throws(() => model.parse(JSON.stringify({phase: 'ready', profiles: Array(33).fill({})})));
assert.equal(model.parse('{"phase":"off","profiles":[]}').radio, false);
for (const text of ['<img src="https://example.invalid/pixel">', '<b>SIM</b>', '&lt;img&gt;', '<script>oops</script>']) {
    assert.doesNotMatch(model.safeText(text), /[<>&]/);
}
assert.equal(model.bytes(0, String), '0 B');
assert.equal(model.bytes(1024, String), '1 KiB');
assert.equal(model.bytes(null, String), '--');
assert.notEqual(model.icon({radio:true,present:true,connected:true,signal:0}), model.icon({radio:true,present:true,connected:true,signal:100}));
for (const name of fs.readdirSync(path.join(__dirname, '../demo/fixtures'))) {
    const parsed = model.parse(fs.readFileSync(path.join(__dirname, '../demo/fixtures', name), 'utf8'));
    assert.ok(parsed.phase);
}
const widget = fs.readFileSync(path.join(__dirname, '../BarWidget.qml'), 'utf8');
assert.match(widget, /tooltipText: Model.safeText/);
assert.match(widget, /text: Model.safeText\(profileRow.modelData.name\)/);
assert.equal((widget.match(/\bText\s*\{/g) || []).length, (widget.match(/textFormat: Text.PlainText/g) || []).length);
console.log('Model, fixtures, and text-boundary tests passed.');

const gpsReady = {connected: true, radio: true, gps: 'disabled'};
assert.equal(model.needsGps(gpsReady, 100, 100), true);
assert.equal(model.needsGps(gpsReady, 99, 100), false);
for (const change of [{connected:false}, {radio:false}, {gps:'enabled'}, {gps:'unsupported'}, {gps:'unknown'}]) {
    assert.equal(model.needsGps({...gpsReady, ...change}, 100, 0), false);
}
