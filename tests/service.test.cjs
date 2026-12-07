// Execute the production QML JavaScript handlers with inert process/Qt adapters.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const model = require('../Model.js');
const service = fs.readFileSync(require.resolve('../Service.qml'), 'utf8');
function body(source, pattern) {
    const match = source.match(pattern);
    assert.ok(match, 'Production handler must be available');
    return match[1];
}
const refresh = body(service, /function refresh\(\) \{([\s\S]*?)\n    }/);
const start = body(service, /function start\(name, uuid, payload\) \{([\s\S]*?)\n    }/);
const exited = body(service, /onExited: function\(code\) \{([\s\S]*?)\n        }\n    }/);
const queue = [];
const operations = [];
const root = {
    busy: false, helper: '/fixture/omacell.py', pendingRefresh: false,
    operation: '', lastError: '', inputData: '', profileLoaded() {}, operationFinished() {},
};
const context = vm.createContext({root, Model: model, proc: {}, output: {text: ''},
    Qt: {callLater: fn => queue.push(fn)}});
root.refresh = () => vm.runInContext(`(function() {${refresh}})()`, context);
root.start = (name, uuid, payload) => {
    Object.assign(context, {name, uuid, payload});
    const accepted = vm.runInContext(`(function() {${start}})()`, context);
    if (accepted) operations.push(name);
    return accepted;
};
// Unqualified identifiers resolve to the QML root's properties and methods.
for (const key of Object.keys(root)) {
    Object.defineProperty(context, key, {get: () => root[key], set: value => { root[key] = value; }});
}
function finish(name, text, code = 0) {
    root.operation = name;
    context.output.text = text;
    context.code = code;
    vm.runInContext(`(function() {${exited}})()`, context);
    while (queue.length) queue.shift()();
}
// The startup timer and manual refresh use the same production handler.
assert.match(service, /triggeredOnStart: true\s+onTriggered: root.refresh\(\)/);
root.refresh();
for (const gps of ['disabled', 'enabled', 'disabled', 'unknown', 'unsupported']) {
    finish('status', JSON.stringify({...model.empty(), connected: true, radio: true, gps}));
    root.refresh();
}
assert.ok(operations.every(name => name === 'status'));
assert.equal(root.start('gps-enable', '/fixture/modem'), false);
assert.equal(root.start('gps-enable', '/fixture/modem', {confirmed: false}), false);
assert.equal(root.start('gps-enable', '/fixture/modem', {confirmed: true}), true);
assert.equal(context.proc.stdinEnabled, true);
assert.equal(JSON.parse(context.inputData).confirmed, true);
for (const success of [true, false]) {
    operations.length = 0;
    finish('gps-enable', JSON.stringify({ok: success, error: 'Permission denied'}), success ? 0 : 1);
    finish('status', JSON.stringify({...model.empty(), connected: true, radio: true, gps: 'disabled'}));
    assert.deepEqual(operations, ['status']);
}
root.pendingRefresh = true;
operations.length = 0;
finish('status', JSON.stringify(model.empty()));
assert.deepEqual(operations, ['status']);
console.log('Service polling and explicit GPS consent tests passed.');

const widget = fs.readFileSync(require.resolve('../BarWidget.qml'), 'utf8');
const requestGps = body(widget, /function requestGps\(\) \{([\s\S]*?)\n    }/);
const confirmGps = body(widget, /function confirmGps\(\) \{([\s\S]*?)\n    }/);
const actions = [];
const panel = vm.createContext({canEnableGps: true, gpsModem: '',
    statusData: {modem: '/fixture/modem'},
    gpsConfirmation: {selectedIndex: 1, forceActiveFocus() {}},
    keys: {forceActiveFocus() {}}, backend: {start: (...args) => actions.push(args)}});
const request = () => vm.runInContext(`(function() {${requestGps}})()`, panel);
const confirm = () => vm.runInContext(`(function() {${confirmGps}})()`, panel);
request();
assert.equal(panel.gpsModem, '/fixture/modem');
assert.equal(panel.gpsConfirmation.selectedIndex, 0); // Cancel is the default.
assert.equal(actions.length, 0);
panel.gpsModem = ''; // Cancel or close the panel.
confirm();
assert.equal(actions.length, 0);
request();
panel.statusData.modem = '/fixture/other';
confirm();
assert.equal(actions.length, 0);
request();
panel.canEnableGps = false; // Polling, disconnect, or externally enabled GPS.
confirm();
assert.equal(actions.length, 0);
panel.canEnableGps = true;
request();
confirm();
confirm();
assert.equal(actions.length, 1);
assert.equal(actions[0][0], 'gps-enable');
assert.equal(actions[0][1], '/fixture/other');
assert.equal(actions[0][2].confirmed, true);
console.log('GPS dialog consent and modem selection tests passed.');
