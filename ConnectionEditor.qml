pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.Ui
import qs.Commons
import qs.Commons as Commons

Column {
    id: root
    property var profile: ({})
    property bool hotspot: false
    property bool busy: false
    property bool saving: false
    signal submitted(var payload)
    signal canceled()
    spacing: Style.space(10)
    function clearSecret() { secret.text = ""; }
    Component.onCompleted: nameField.forceActiveFocus()
    Keys.onEscapePressed: event => { root.canceled(); event.accepted = true; }
    Text {
        width: parent.width
        textFormat: Text.PlainText
        text: root.hotspot ? "Start Wi-Fi hotspot" : (root.profile.uuid ? "Edit mobile connection" : "Add mobile connection")
        color: Commons.Color.popups.text
        font.family: Style.font.family
        font.pixelSize: Style.font.subtitle
        wrapMode: Text.Wrap
    }
    TextField {
        id: nameField
        width: parent.width
        text: root.hotspot ? (root.profile.ssid || "Omacell") : (root.profile.name || "")
        placeholderText: root.hotspot ? "Wi-Fi name" : "Connection name"
        maximumLength: root.hotspot ? 32 : 80
        enabled: !root.saving
    }
    TextField {
        id: apn
        visible: !root.hotspot
        width: parent.width
        text: root.profile.apn || ""
        placeholderText: "APN (for example, m-air.jp)"
        maximumLength: 100
        enabled: !root.saving
    }
    TextField {
        id: username
        visible: !root.hotspot
        width: parent.width
        text: root.profile.username || ""
        placeholderText: "Username (optional)"
        maximumLength: 128
        enabled: !root.saving
    }
    TextField {
        id: secret
        width: parent.width
        password: true
        placeholderText: root.hotspot ? "Wi-Fi password (8–63 ASCII characters)" : "Password (blank keeps the saved password)"
        maximumLength: root.hotspot ? 63 : 256
        enabled: !root.saving
    }
    Dropdown {
        id: auth
        visible: !root.hotspot
        width: parent.width
        label: "Authentication"
        value: root.profile.auth || "auto"
        options: [{value:"auto",label:"Automatic"}, {value:"chap",label:"CHAP"}, {value:"pap",label:"PAP"}, {value:"pap-chap",label:"PAP or CHAP"}, {value:"none",label:"None"}, {value:"unchanged",label:"Keep existing method"}]
        onChanged: value => auth.value = value
        enabled: !root.saving
    }
    Dropdown {
        id: metered
        visible: !root.hotspot
        width: parent.width
        label: "Metered connection"
        value: root.profile.metered || "yes"
        options: [{value:"yes",label:"Yes"}, {value:"no",label:"No"}, {value:"default",label:"Automatic"}]
        onChanged: value => metered.value = value
        enabled: !root.saving
    }
    Toggle {
        id: automatic
        visible: !root.hotspot
        width: parent.width
        label: "Connect automatically"
        checked: root.profile.autoconnect || false
        onClicked: checked = !checked
        enabled: !root.saving
    }
    Text {
        width: parent.width
        textFormat: Text.PlainText
        text: root.hotspot ? "Starting the hotspot can disconnect this laptop from Wi-Fi. Devices share the current default internet route and can use your mobile allowance."
            : "Saving does not reconnect an active connection. Changes apply when you reconnect."
        color: Commons.Color.popups.text
        font.family: Style.font.family
        font.pixelSize: Style.font.bodySmall
        wrapMode: Text.Wrap
    }
    RowLayout {
        width: parent.width
        Button { text: "Cancel"; focusable: true; enabled: !root.saving; onClicked: root.canceled() }
        Button {
            text: root.hotspot ? "Start hotspot" : "Save"
            focusable: true
            enabled: !root.busy && nameField.text.trim() !== "" && (root.hotspot ? secret.text.length >= 8 : apn.text.trim() !== "")
            onClicked: root.submitted(root.hotspot
                ? {ssid: nameField.text, password: secret.text, confirmed: true}
                : {uuid: root.profile.uuid || "", name: nameField.text, apn: apn.text, username: username.text,
                   password: secret.text, auth: auth.value, metered: metered.value, autoconnect: automatic.checked})
        }
    }
}
