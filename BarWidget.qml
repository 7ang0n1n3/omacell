pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.Ui
import qs.Commons
import qs.Commons as Commons
import "Model.js" as Model

Panel {
    id: root
    moduleName: "io.github.7ang0n1n3.cellular"
    ipcTarget: "io.github.7ang0n1n3.cellular.panel"
    property var shell: null
    property var service: null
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
    property int cursor: 0
    readonly property int actionCount: 2 + statusData.profiles.length
    readonly property string statusText: acting ? strings.t("working") : strings.t("state." + statusData.phase)
    implicitWidth: button.implicitWidth
    implicitHeight: button.implicitHeight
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
        else if (statusData.profiles[cursor - 2]) useProfile(statusData.profiles[cursor - 2]);
    }
    onOpenedChanged: if (opened) { cursor = 0; refresh(); }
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
                                interactive: root.statusData.hardware && !root.previewJson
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
                    Repeater {
                        model: root.statusData.profiles
                        delegate: Button {
                            required property var modelData
                            required property int index
                            width: bodyColumn.width
                            text: Model.safeText(modelData.name) + "  ·  " + strings.t(root.statusData.connected && root.statusData.uuid === modelData.uuid ? "disconnect" : "connect")
                            leftAlign: true
                            bordered: true
                            selected: root.statusData.connected && root.statusData.uuid === modelData.uuid
                            hasCursor: root.cursor === index + 2
                            foreground: root.foreground
                            enabled: !root.busy && root.statusData.radio && root.statusData.hardware && root.statusData.present && root.statusData.phase !== "locked"
                            onClicked: root.useProfile(modelData)
                            onHovered: function(on) { if (on) root.cursor = index + 2; }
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
    }
}
