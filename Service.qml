import QtQuick
import Quickshell.Io
import "Model.js" as Model

Item {
    id: root
    property string omarchyPath: ""
    property var shell: null
    property var manifest: null
    property var statusData: Model.empty()
    property string lastError: ""
    property string operation: ""
    property bool pendingRefresh: false
    property double gpsRetryAt: 0
    readonly property bool busy: proc.running
    readonly property string helper: decodeURIComponent(Qt.resolvedUrl("omacell.py").toString().replace(/^file:\/\//, ""))
    signal profileLoaded(var profile)
    signal operationFinished(string name, bool success)
    property string inputData: ""
    function refresh() {
        if (busy) { pendingRefresh = true; return; }
        start("status", "");
    }
    function start(name, uuid, payload) {
        if (busy) return false;
        if (["status", "gps-enable", "radio-on", "radio-off", "connect", "disconnect", "profile-get", "profile-save", "profile-delete", "hotspot-start", "hotspot-stop"].indexOf(name) < 0) return false;
        operation = name;
        if (name !== "status") lastError = "";
        proc.command = ["timeout", "55", "python3", helper, name];
        if (uuid) proc.command = proc.command.concat([uuid]);
        inputData = payload ? JSON.stringify(payload) : "";
        proc.stdinEnabled = inputData !== "";
        proc.running = true;
        return true;
    }
    Process {
        id: proc
        onStarted: {
            if (root.inputData) write(root.inputData);
            root.inputData = "";
            stdinEnabled = false;
        }
        stdout: StdioCollector { id: output; waitForEnd: true }
        stderr: StdioCollector { waitForEnd: true }
        onExited: function(code) {
            var completed = root.operation;
            var success = false;
            var loadedProfile = null;
            root.inputData = "";
            var wasStatus = root.operation === "status";
            try {
                if (code === 124) throw new Error("The cellular command timed out.");
                if (wasStatus) {
                    if (code !== 0) throw new Error("The status reader failed.");
                    root.statusData = Model.parse(output.text);
                } else {
                    var result = JSON.parse(output.text);
                    if (code !== 0 || !result.ok) throw new Error(result.error || "The mobile data action failed.");
                    if (completed === "profile-get") loadedProfile = result.profile;
                }
                success = true;
            } catch (error) {
                root.lastError = String(error.message || error).slice(0, 360);
                if (wasStatus) { var failed = Model.empty(); failed.phase = "error"; root.statusData = failed; }
            }
            root.operation = "";
            if (loadedProfile) root.profileLoaded(loadedProfile);
            root.operationFinished(completed, success);
            if (wasStatus && success) {
                if (!root.statusData.connected) root.gpsRetryAt = 0;
                if (Model.needsGps(root.statusData, Date.now(), root.gpsRetryAt)) {
                    root.gpsRetryAt = Date.now() + 60000;
                    Qt.callLater(function() { root.start("gps-enable", ""); });
                    return;
                }
            }
            if (!wasStatus || root.pendingRefresh) {
                root.pendingRefresh = false;
                Qt.callLater(root.refresh);
            }
        }
    }
    Timer {
        interval: root.statusData.present && root.statusData.radio ? 15000 : 60000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: root.refresh()
    }
    IpcHandler {
        target: "io.github.7ang0n1n3.omacell"
        function refresh(): void { root.lastError = ""; root.refresh(); }
        function status(): string { return JSON.stringify({data: root.statusData, busy: root.busy, error: root.lastError}); }
        function radioOn(): bool { return root.start("radio-on", ""); }
        function radioOff(): bool { return root.start("radio-off", ""); }
        function connectProfile(uuid: string): bool { return root.start("connect", uuid); }
        function disconnectProfile(uuid: string): bool { return root.start("disconnect", uuid); }
    }
}
