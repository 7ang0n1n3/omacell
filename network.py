"""Profile and hotspot operations through libnm. Secrets travel over D-Bus."""
import re
import uuid as uuidlib

HOTSPOT_UUID = str(uuidlib.uuid5(uuidlib.NAMESPACE_URL, "io.github.7ang0n1n3.omacell/hotspot"))
MARKER = "omacell.hotspot"
UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\Z")


class NetworkError(Exception):
    pass


def libraries():
    try:
        import gi
        gi.require_version("NM", "1.0")
        from gi.repository import NM, GLib, Gio
        return NM, GLib, Gio
    except (ImportError, ValueError):
        raise NetworkError("Install python-gobject and libnm to manage profiles and hotspots.")


def client():
    NM, _, _ = libraries()
    result = NM.Client.new(None)
    if not result.get_nm_running():
        raise NetworkError("NetworkManager is not running.")
    return result


def await_call(begin, finish):
    _, GLib, Gio = libraries()
    loop = GLib.MainLoop()
    cancel = Gio.Cancellable.new()
    outcome = {}

    def done(source, result, *unused):
        try:
            outcome["value"] = finish(result)
        except Exception as error:
            outcome["error"] = error
        loop.quit()

    def expired():
        outcome["error"] = NetworkError("NetworkManager did not respond. Refresh before you retry.")
        cancel.cancel()
        loop.quit()
        return False

    timer = GLib.timeout_add_seconds(18, expired)
    try:
        begin(cancel, done)
        if not outcome:
            loop.run()
        if "error" in outcome:
            raise outcome["error"]
        return outcome.get("value")
    finally:
        if GLib.MainContext.default().find_source_by_id(timer):
            GLib.source_remove(timer)


def mobile(connection_client, uuid):
    if not isinstance(uuid, str) or not UUID.fullmatch(uuid):
        raise NetworkError("Select a saved mobile connection.")
    connection = connection_client.get_connection_by_uuid(uuid)
    if not connection or connection.get_connection_type() != "gsm":
        raise NetworkError("Only saved mobile connections can be edited or deleted.")
    return connection


def text_field(data, name, maximum, required=False, trim=True):
    value = data.get(name, "")
    if not isinstance(value, str) or len(value) > maximum or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise NetworkError(f"Invalid {name}.")
    value = value.strip() if trim else value
    if required and not value:
        raise NetworkError(f"Enter {name}.")
    return value


def validated_profile(data):
    if not isinstance(data, dict):
        raise NetworkError("Invalid profile data.")
    result = {
        "name": text_field(data, "name", 80, True),
        "apn": text_field(data, "apn", 100, True),
        "username": text_field(data, "username", 128),
        "password": text_field(data, "password", 256, trim=False),
        "uuid": text_field(data, "uuid", 36),
        "auth": data.get("auth", "auto"),
        "metered": data.get("metered", "yes"),
        "autoconnect": data.get("autoconnect", False),
    }
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?", result["apn"]) or ".." in result["apn"]:
        raise NetworkError("The APN must contain only letters, numbers, dots, and hyphens.")
    if result["uuid"] and not UUID.fullmatch(result["uuid"]):
        raise NetworkError("Invalid mobile profile identifier.")
    if result["auth"] not in ("auto", "pap", "chap", "pap-chap", "none", "unchanged"):
        raise NetworkError("Select a supported authentication method.")
    if result["auth"] == "unchanged" and not result["uuid"]:
        raise NetworkError("Select an authentication method for the new connection.")
    if result["metered"] not in ("default", "yes", "no") or type(result["autoconnect"]) is not bool:
        raise NetworkError("Invalid connection preferences.")
    return result


def auth_name(ppp):
    if ppp is None:
        return "auto"
    allowed = {name for name in ("pap", "chap", "eap", "mschap", "mschapv2") if not ppp.get_property("refuse-" + name)}
    return {frozenset(("pap", "chap", "eap", "mschap", "mschapv2")): "auto",
            frozenset(("pap",)): "pap", frozenset(("chap",)): "chap",
            frozenset(("pap", "chap")): "pap-chap", frozenset(): "none"}.get(frozenset(allowed), "unchanged")


def profile_get(uuid):
    NM, _, _ = libraries()
    nm = client()
    remote = mobile(nm, uuid)
    conn = remote.get_setting_connection()
    gsm = remote.get_setting_gsm()
    return {"uuid": uuid, "name": conn.get_id(), "apn": gsm.get_apn() or "",
            "username": gsm.get_username() or "", "auth": auth_name(remote.get_setting_ppp()),
            "autoconnect": conn.get_autoconnect(),
            "metered": {int(NM.Metered.YES): "yes", int(NM.Metered.NO): "no"}.get(int(conn.get_metered()), "default")}


def write_connection(nm, connection, remote=None):
    NM, GLib, _ = libraries()
    connection.verify()
    settings = connection.to_dbus(NM.ConnectionSerializationFlags.ALL)
    if remote:
        args = GLib.Variant("a{sv}", {"version-id": GLib.Variant("t", remote.get_version_id())})
        await_call(lambda cancel, done: remote.update2(settings,
            NM.SettingsUpdate2Flags.TO_DISK | NM.SettingsUpdate2Flags.BLOCK_AUTOCONNECT,
            args, cancel, done, None), remote.update2_finish)
        return remote
    result = await_call(lambda cancel, done: nm.add_connection2(settings,
        NM.SettingsAddConnection2Flags.TO_DISK | NM.SettingsAddConnection2Flags.BLOCK_AUTOCONNECT,
        None, False, cancel, done, None), nm.add_connection2_finish)
    return result[0]


def profile_save(data):
    data = validated_profile(data)
    NM, _, _ = libraries()
    nm = client()
    remote = mobile(nm, data["uuid"]) if data["uuid"] else None
    connection = NM.SimpleConnection.new_clone(remote) if remote else NM.SimpleConnection.new()
    if not remote:
        base = NM.SettingConnection.new()
        base.set_property("uuid", str(uuidlib.uuid4()))
        base.set_property("type", "gsm")
        connection.add_setting(base)
        connection.add_setting(NM.SettingGsm.new())
        for cls in (NM.SettingIP4Config, NM.SettingIP6Config):
            setting = cls.new()
            setting.set_property("method", "auto")
            setting.set_property("route-metric", 700)
            connection.add_setting(setting)
    base = connection.get_setting_connection()
    base.set_property("id", data["name"])
    base.set_property("autoconnect", data["autoconnect"])
    base.set_property("metered", {"default": NM.Metered.UNKNOWN, "yes": NM.Metered.YES, "no": NM.Metered.NO}[data["metered"]])
    gsm = connection.get_setting_gsm()
    gsm.set_property("auto-config", False)
    gsm.set_property("apn", data["apn"])
    gsm.set_property("username", data["username"] or None)
    # Omitted secrets remain in NetworkManager. Never request existing passwords.
    if data["password"]:
        gsm.set_property("password", data["password"])
        gsm.set_property("password-flags", NM.SettingSecretFlags.NONE)
    if data["auth"] != "unchanged":
        ppp = connection.get_setting_ppp() or NM.SettingPpp.new()
        allowed = {"auto": ("pap", "chap", "eap", "mschap", "mschapv2"), "pap": ("pap",),
                   "chap": ("chap",), "pap-chap": ("pap", "chap"), "none": ()}[data["auth"]]
        for method in ("pap", "chap", "eap", "mschap", "mschapv2"):
            ppp.set_property("refuse-" + method, method not in allowed)
        connection.add_setting(ppp)
    write_connection(nm, connection, remote)
    return {"uuid": base.get_uuid()}


def profile_delete(uuid):
    nm = client()
    remote = mobile(nm, uuid)
    await_call(lambda cancel, done: remote.delete_async(cancel, done, None), remote.delete_finish)


def owned_hotspot(nm):
    NM, _, _ = libraries()
    remote = nm.get_connection_by_uuid(HOTSPOT_UUID)
    if remote:
        setting = remote.get_setting(NM.SettingUser)
        if remote.get_connection_type() != "802-11-wireless" or not setting or setting.get_data(MARKER) != "1":
            raise NetworkError("Another profile uses the Omacell hotspot identifier.")
    return remote


def wifi_devices(nm):
    NM, _, _ = libraries()
    return [device for device in nm.get_devices() if isinstance(device, NM.DeviceWifi)
            and device.get_capabilities() & NM.DeviceWifiCapabilities.AP and device.get_managed()]


def hotspot_status():
    try:
        NM, _, _ = libraries()
        nm = client()
        active = next((a for a in nm.get_active_connections() if a.get_uuid() == HOTSPOT_UUID), None)
        remote = owned_hotspot(nm)
        wifi = remote.get_setting_wireless() if remote else None
        ssid = bytes(wifi.get_ssid().get_data()).decode("utf-8", "replace") if wifi and wifi.get_ssid() else "Omacell"
        return {"available": bool(wifi_devices(nm)), "active": bool(active and active.get_state() == NM.ActiveConnectionState.ACTIVATED), "ssid": ssid[:32], "error": ""}
    except Exception:
        return {"available": False, "active": False, "ssid": "Omacell", "error": "Hotspot controls require python-gobject, libnm, and a compatible Wi-Fi adapter."}


def validated_hotspot(data):
    if not isinstance(data, dict) or data.get("confirmed") is not True:
        raise NetworkError("Confirm that starting the hotspot can disconnect Wi-Fi.")
    ssid = text_field(data, "ssid", 32, True)
    password = text_field(data, "password", 63, True, trim=False)
    if len(ssid.encode("utf-8")) > 32 or not 8 <= len(password) <= 63 or not password.isascii():
        raise NetworkError("Use a Wi-Fi name up to 32 bytes and an ASCII password from 8 to 63 characters.")
    return ssid, password


def hotspot_start(data):
    ssid, password = validated_hotspot(data)
    NM, GLib, _ = libraries()
    nm = client()
    if not any(a.get_connection_type() == "gsm" and a.get_state() == NM.ActiveConnectionState.ACTIVATED for a in nm.get_active_connections()):
        raise NetworkError("Connect mobile data before you start the hotspot.")
    devices = wifi_devices(nm)
    if not devices or not nm.wireless_get_enabled():
        raise NetworkError("Enable a Wi-Fi adapter that supports hotspots first.")
    if not nm.wireless_hardware_get_enabled():
        raise NetworkError("The Wi-Fi hardware radio is blocked.")
    # Do not disconnect an unrelated access point managed outside Omacell.
    device = next((d for d in devices if d.get_mode() != getattr(NM, "80211Mode").AP), None)
    if device is None:
        raise NetworkError("The available Wi-Fi adapters already host an access point.")
    remote = owned_hotspot(nm)
    if any(a.get_uuid() == HOTSPOT_UUID for a in nm.get_active_connections()):
        raise NetworkError("Stop the existing Omacell hotspot before you start another.")
    connection = NM.SimpleConnection.new()
    base = NM.SettingConnection.new()
    base.set_property("id", "Omacell hotspot")
    base.set_property("uuid", HOTSPOT_UUID)
    base.set_property("type", "802-11-wireless")
    base.set_property("autoconnect", False)
    base.set_property("interface-name", device.get_iface())
    connection.add_setting(base)
    marker = NM.SettingUser.new()
    marker.set_data(MARKER, "1")
    connection.add_setting(marker)
    wifi = NM.SettingWireless.new()
    wifi.set_property("ssid", GLib.Bytes.new(ssid.encode("utf-8")))
    wifi.set_property("mode", "ap")
    wifi.set_property("band", "bg")
    connection.add_setting(wifi)
    security = NM.SettingWirelessSecurity.new()
    security.set_property("key-mgmt", "wpa-psk")
    security.set_property("psk", password)
    connection.add_setting(security)
    ipv4 = NM.SettingIP4Config.new()
    ipv4.set_property("method", "shared")
    connection.add_setting(ipv4)
    ipv6 = NM.SettingIP6Config.new()
    ipv6.set_property("method", "disabled")
    connection.add_setting(ipv6)
    remote = write_connection(nm, connection, remote)
    active = await_call(lambda cancel, done: nm.activate_connection_async(remote, device, None, cancel, done, None), nm.activate_connection_finish)
    if not active:
        raise NetworkError("NetworkManager did not start the hotspot.")
    loop = GLib.MainLoop()
    expired = [False]
    def changed(*unused):
        if active.get_state() in (NM.ActiveConnectionState.ACTIVATED, NM.ActiveConnectionState.DEACTIVATED):
            loop.quit()
    def timeout():
        expired[0] = True
        loop.quit()
        return False
    handler = active.connect("notify::state", changed)
    timer = GLib.timeout_add_seconds(20, timeout)
    try:
        if active.get_state() not in (NM.ActiveConnectionState.ACTIVATED, NM.ActiveConnectionState.DEACTIVATED):
            loop.run()
        if expired[0] or active.get_state() != NM.ActiveConnectionState.ACTIVATED:
            if active.get_state() != NM.ActiveConnectionState.DEACTIVATED:
                await_call(lambda cancel, done: nm.deactivate_connection_async(active, cancel, done, None), nm.deactivate_connection_finish)
            raise NetworkError("The hotspot did not activate. Reconnect Wi-Fi if needed.")
    finally:
        active.disconnect(handler)
        if GLib.MainContext.default().find_source_by_id(timer):
            GLib.source_remove(timer)


def hotspot_stop():
    nm = client()
    owned_hotspot(nm)
    for active in nm.get_active_connections():
        if active.get_uuid() == HOTSPOT_UUID:
            await_call(lambda cancel, done: nm.deactivate_connection_async(active, cancel, done, None), nm.deactivate_connection_finish)
