pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.Ui
import qs.Commons
import qs.Commons as Commons
import "Model.js" as Model

Panel {
    id: root
    moduleName: "io.github.7ang0n1n3.omacell"
    ipcTarget: "io.github.7ang0n1n3.omacell.panel"
    property var shell: null
    property var service: null
    // Panel does not inherit the bar geometry properties from qs.Ui.BarWidget.
    readonly property bool vertical: root.bar ? root.bar.vertical : false
    readonly property int barSize: root.bar ? root.bar.barSize : Style.bar.sizeHorizontal
    // Preview input never starts a process or changes the real radio.
    property string previewJson: ""
    readonly property var backend: service || (shell ? shell.serviceFor(moduleName)
        : (bar && bar.shell ? bar.shell.serviceFor(moduleName) : null))
    readonly property var statusData: previewJson ? Model.parse(previewJson) : (backend ? backend.statusData : Model.empty())
    readonly property bool busy: !previewJson && (!backend || backend.busy)
    readonly property bool acting: backend && backend.operation !== "" && backend.operation !== "status"
    readonly property string problem: previewJson ? (statusData.error || "")
        : ((backend ? backend.lastError : "") || statusData.error || "")
    readonly property color foreground: Commons.Color.popups.text
    readonly property color dim: Qt.darker(foreground, 1.5)
    property var editorProfile: ({})
    property string editorMode: ""
    property var deleteProfile: null
    property string gpsModem: ""
    property string gpsAction: ""
    readonly property bool canEnableGps: !busy && !previewJson && statusData.connected
        && statusData.radio && statusData.gps === "disabled" && !!statusData.modem
    readonly property bool canDisableGps: !busy && !previewJson && !!statusData.modem
        && statusData.gps === "enabled"
    function closeEditor() {
        if (editor.item) editor.item.clearSecret();
        editorMode = "";
        keys.forceActiveFocus();
    }
    Connections {
        target: root.backend
        function onProfileLoaded(profile) {
            if (!root.opened) return;
            root.editorProfile = profile;
            root.editorMode = "profile";
        }
        function onOperationFinished(name, success) {
            if (success && (name === "profile-save" || name === "hotspot-start")) root.closeEditor();
        }
    }
    property int cursor: 0
    readonly property int actionCount: 5 + statusData.profiles.length * 3
    readonly property string statusText: acting ? strings.t("working") : strings.t("state." + statusData.phase)
    implicitWidth: root.vertical ? root.barSize : button.implicitWidth
    implicitHeight: root.vertical ? button.implicitHeight : root.barSize
    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
    function refresh() {
        if (backend && !previewJson) { backend.lastError = ""; backend.refresh(); }
    }
    function toggleRadio() {
        if (!busy && !previewJson && statusData.hardware) backend.start(statusData.radio ? "radio-off" : "radio-on", "");
    }
    function useProfile(profile) {
        if (busy || previewJson || !statusData.radio || !statusData.hardware || !statusData.present || statusData.phase === "locked") return;
        backend.start(statusData.connected && profile.uuid === statusData.uuid ? "disconnect" : "connect", profile.uuid);
    }
    function activate() {
        if (cursor === 0) toggleRadio();
        else if (cursor === 1) refresh();
        else if (cursor === 2) { editorProfile = ({}); editorMode = "profile"; }
        else if (cursor === 3) hotspotAction();
        else if (cursor === 4) requestGps();
        else {
            var profile = statusData.profiles[Math.floor((cursor - 5) / 3)];
            if (!profile || busy || previewJson) return;
            var action = (cursor - 5) % 3;
            if (action === 0) useProfile(profile);
            else if (action === 1) backend.start("profile-get", profile.uuid);
            else requestDelete(profile);
        }
    }
    function hotspotAction() {
        if (busy || previewJson) return;
        var hotspot = statusData.hotspot || {};
        if (hotspot.active) backend.start("hotspot-stop", "");
        else if (hotspot.available && statusData.connected) {
            editorProfile = {ssid: hotspot.ssid || "Omacell"}; editorMode = "hotspot";
        }
    }
    function requestGps() {
        if (!canEnableGps && !canDisableGps) return;
        gpsModem = statusData.modem;
        gpsAction = canEnableGps ? "enable" : "disable";
        gpsConfirmation.selectedIndex = 0;
        gpsConfirmation.forceActiveFocus();
    }
    function confirmGps() {
        var modem = gpsModem;
        var action = gpsAction;
        gpsModem = "";
        gpsAction = "";
        keys.forceActiveFocus();
        if (modem && statusData.modem === modem
            && ((action === "enable" && canEnableGps) || (action === "disable" && canDisableGps)))
            backend.start("gps-" + action, modem, {confirmed: true});
    }
    function requestDelete(profile) {
        deleteProfile = profile;
        deletion.selectedIndex = 0;
        deletion.forceActiveFocus();
    }
    onOpenedChanged: {
        if (opened) { cursor = 0; refresh(); }
        else { closeEditor(); deleteProfile = null; gpsModem = ""; }
    }
    onActionCountChanged: cursor = Math.min(cursor, actionCount - 1)
    BarIconButton {
        id: button
        anchors.fill: parent
        bar: root.bar
        text: Model.icon(root.statusData)
        dimmed: !root.statusData.connected
        tooltipText: Model.safeText(strings.t("title") + ": " + root.statusText
            + (root.statusData.carrier ? " · " + root.statusData.carrier : ""))
        onPressed: function(mouseButton) {
            if (mouseButton === Qt.MiddleButton) root.refresh();
            else root.toggle();
        }
    }
    KeyboardPanel {
        id: popup
        anchorItem: button
        owner: root
        bar: root.bar
        open: root.opened
        focusTarget: keys
        contentWidth: popup.fittedContentWidth(Style.space(400))
        contentHeight: popup.fittedContentHeight(bodyColumn.implicitHeight)
        PanelKeyCatcher {
            id: keys
            anchors.fill: parent
            blocked: root.editorMode !== "" || root.deleteProfile !== null || root.gpsModem !== ""
            onCloseRequested: root.close()
            onTabRequested: function(direction) { root.cursor = (root.cursor + direction + root.actionCount) % root.actionCount; }
            onMoveRequested: function(dx, dy) { root.cursor = (root.cursor + (dy || dx) + root.actionCount) % root.actionCount; }
            onActivateRequested: root.activate()
            onTextKey: function(text) {
                if (text.toLowerCase() === "r") root.refresh();
                if (text.toLowerCase() === "t") root.toggleRadio();
            }
            Flickable {
                anchors.fill: parent
                contentHeight: bodyColumn.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: bodyColumn
                    width: parent.width
                    spacing: Style.space(12)
                    PanelHero {
                        width: parent.width
                        title: strings.t("title")
                        meta: root.statusText
                        detail: root.statusData.connected ? (root.statusData.technology || "") : ""
                        foreground: root.foreground
                        iconOpacity: root.statusData.radio ? 1 : 0.5
                        iconComponent: Component {
                            Text {
                                textFormat: Text.PlainText
                                text: Model.icon(root.statusData)
                                color: root.foreground
                                font.family: Style.font.family
                                font.pixelSize: Style.font.display
                            }
                        }
                        trailingControl: Component {
                            ToggleSwitch {
                                checked: root.statusData.radio
                                busy: root.busy
                                interactive: root.statusData.hardware && !root.previewJson && root.editorMode === "" && root.deleteProfile === null
                                hasCursor: root.cursor === 0
                                foreground: root.foreground
                                onToggled: root.toggleRadio()
                                onHovered: function(on) { if (on) root.cursor = 0; }
                                PanelToolTip {
                                    visible: parent.containsMouse
                                    text: strings.t(root.statusData.radio ? "turnOff" : "turnOn")
                                }
                            }
                        }
                    }
                    Text {
                        width: parent.width
                        visible: root.problem !== "" || ["locked", "failed", "blocked", "no-modem"].indexOf(root.statusData.phase) >= 0
                        textFormat: Text.PlainText
                        text: root.problem || (root.statusData.phase === "failed" ? root.statusData.failure : strings.t("help." + root.statusData.phase))
                        color: Commons.Color.urgent
                        font.family: Style.font.family
                        font.pixelSize: Style.font.bodySmall
                        wrapMode: Text.Wrap
                    }
                    Loader {
                        id: editor
                        width: parent.width
                        active: root.editorMode !== ""
                        visible: active
                        height: active && item ? item.implicitHeight : 0
                        sourceComponent: Component {
                            ConnectionEditor {
                                profile: root.editorProfile
                                hotspot: root.editorMode === "hotspot"
                                busy: root.busy
                                saving: root.acting
                                onCanceled: root.closeEditor()
                                onSubmitted: payload => root.backend.start(root.editorMode === "hotspot" ? "hotspot-start" : "profile-save", "", payload)
                            }
                        }
                    }
                    Column {
                        width: parent.width
                        visible: root.editorMode === ""
                        spacing: Style.space(12)
                    RowLayout {
                        width: parent.width
                        Text {
                            Layout.fillWidth: true
                            textFormat: Text.PlainText
                            text: root.statusData.connection || root.statusData.carrier || strings.t("profiles")
                            font.family: Style.font.family
                            font.pixelSize: Style.font.subtitle
                            font.bold: true
                            color: root.foreground
                            elide: Text.ElideRight
                        }
                        Button {
                            text: strings.t("refresh")
                            foreground: root.foreground
                            hasCursor: root.cursor === 1
                            enabled: !root.busy
                            onClicked: root.refresh()
                            onHovered: function(on) { if (on) root.cursor = 1; }
                        }
                    }
                    RowLayout {
                        width: parent.width
                        Button {
                            text: "Add connection"
                            hasCursor: root.cursor === 2
                            enabled: !root.busy && !root.previewJson
                            onClicked: { root.editorProfile = ({}); root.editorMode = "profile"; }
                        }
                        Button {
                            text: (root.statusData.hotspot || {}).active ? "Stop hotspot" : "Wi-Fi hotspot"
                            hasCursor: root.cursor === 3
                            enabled: !root.busy && !root.previewJson && ((root.statusData.hotspot || {}).active || ((root.statusData.hotspot || {}).available && root.statusData.connected))
                            onClicked: root.hotspotAction()
                        }
                    }
                    Button {
                        text: strings.t(root.canDisableGps ? "gps.disable" : "gps.enable")
                        hasCursor: root.cursor === 4
                        enabled: root.canEnableGps || root.canDisableGps
                        onClicked: root.requestGps()
                    }
                    Repeater {
                        model: root.statusData.profiles
                        delegate: RowLayout {
                            id: profileRow
                            required property var modelData
                            required property int index
                            width: bodyColumn.width
                            Button {
                                Layout.fillWidth: true
                                text: Model.safeText(profileRow.modelData.name) + " · " + strings.t(root.statusData.connected && root.statusData.uuid === profileRow.modelData.uuid ? "disconnect" : "connect")
                                leftAlign: true
                                bordered: true
                                selected: root.statusData.connected && root.statusData.uuid === profileRow.modelData.uuid
                                hasCursor: root.cursor === profileRow.index * 3 + 5
                                foreground: root.foreground
                                enabled: !root.busy && root.statusData.radio && root.statusData.hardware && root.statusData.present && root.statusData.phase !== "locked"
                                onClicked: root.useProfile(profileRow.modelData)
                            }
                            Button {
                                text: "Edit"
                                hasCursor: root.cursor === profileRow.index * 3 + 6
                                enabled: !root.busy && !root.previewJson
                                onClicked: root.backend.start("profile-get", profileRow.modelData.uuid)
                            }
                            Button {
                                text: "Delete"
                                hasCursor: root.cursor === profileRow.index * 3 + 7
                                enabled: !root.busy && !root.previewJson
                                onClicked: root.requestDelete(profileRow.modelData)
                            }
                        }
                    }
                    Text {
                        width: parent.width
                        visible: root.statusData.profiles.length === 0 && root.statusData.phase !== "loading"
                        textFormat: Text.PlainText
                        text: strings.t("noProfiles")
                        color: root.dim
                        font.family: Style.font.family
                        font.pixelSize: Style.font.bodySmall
                        wrapMode: Text.Wrap
                    }
                    PanelSeparator { foreground: root.foreground }
                    Repeater {
                        model: [
                            ["Wi-Fi hotspot", (root.statusData.hotspot || {}).active ? "Sharing · " + root.statusData.hotspot.ssid : ((root.statusData.hotspot || {}).error || "Off")],
                            [strings.t("carrier"), root.statusData.carrier || "--"],
                            [strings.t("signal"), typeof root.statusData.signal === "number" ? Commons.I18n.formatNumber(root.statusData.signal) + "%" + (root.statusData.signalRecent ? "" : " · " + strings.t("lastReported")) : "--"],
                            [strings.t("registration"), root.statusData.registration || "--"],
                            [strings.t("apn"), root.statusData.apn || "--"],
                            [strings.t("ip"), root.statusData.address || "--"],
                            [strings.t("dns"), root.statusData.dns || "--"],
                            [strings.t("route"), root.statusData.connected && typeof root.statusData.preferred === "boolean" ? strings.t(root.statusData.preferred ? "preferred" : "backup") : "--"],
                            [strings.t("metered"), root.statusData.metered || "--"],
                            [strings.t("received"), Model.bytes(root.statusData.rx, Commons.I18n.formatNumber)],
                            [strings.t("sent"), Model.bytes(root.statusData.tx, Commons.I18n.formatNumber)],
                            [strings.t("modem"), root.statusData.model || "--"],
                            [strings.t("slot"), root.statusData.slot || "--"],
                            [strings.t("gps"), strings.t("gps." + root.statusData.gps)]
                        ]
                        delegate: RowLayout {
                            required property var modelData
                            width: bodyColumn.width
                            spacing: Style.space(16)
                            Text {
                                textFormat: Text.PlainText
                                text: modelData[0]
                                color: root.dim
                                font.family: Style.font.family
                                font.pixelSize: Style.font.bodySmall
                            }
                            Text {
                                Layout.fillWidth: true
                                textFormat: Text.PlainText
                                text: modelData[1]
                                horizontalAlignment: Text.AlignRight
                                elide: Text.ElideMiddle
                                color: root.foreground
                                font.family: Style.font.family
                                font.pixelSize: Style.font.bodySmall
                            }
                        }
                    }
                    Text {
                        width: parent.width
                        textFormat: Text.PlainText
                        text: strings.t("footer")
                        color: root.dim
                        font.family: Style.font.family
                        font.pixelSize: Style.font.caption
                        wrapMode: Text.Wrap
                    }
                    }
                }
            }
            ConfirmDialog {
                id: gpsConfirmation
                anchors.fill: parent
                opened: root.gpsModem !== ""
                message: strings.t(root.gpsAction === "disable" ? "gps.disableMessage" : "gps.confirmMessage")
                confirmText: strings.t(root.gpsAction === "disable" ? "gps.disableConfirm" : "gps.confirm")
                selectedIndex: 0
                Keys.onPressed: event => { event.accepted = handleKey(event); }
                onCanceled: { root.gpsModem = ""; keys.forceActiveFocus(); }
                onConfirmed: root.confirmGps()
            }
            ConfirmDialog {
                id: deletion
                anchors.fill: parent
                opened: root.deleteProfile !== null
                message: "Delete “" + (root.deleteProfile ? root.deleteProfile.name : "") + "”? This removes the saved connection. If it is active, mobile data will disconnect."
                confirmText: "Delete"
                selectedIndex: 0
                Keys.onPressed: event => { event.accepted = handleKey(event); }
                onCanceled: { root.deleteProfile = null; keys.forceActiveFocus(); }
                onConfirmed: {
                    if (!root.busy && root.deleteProfile && !root.previewJson) {
                        root.backend.start("profile-delete", root.deleteProfile.uuid);
                        root.deleteProfile = null;
                        keys.forceActiveFocus();
                    }
                }
            }
        }
    }
}
