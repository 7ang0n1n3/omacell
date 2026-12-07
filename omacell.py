#!/usr/bin/env python3
"""Small, bounded NetworkManager/ModemManager adapter. No credential access."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\Z")
MODEM = re.compile(r"/org/freedesktop/ModemManager1/Modem/[0-9]+\Z")
LIMIT = 262144


class Failure(Exception):
    def __init__(self, message, kind="error"):
        super().__init__(message)
        self.kind = kind


def clean(value, limit=160):
    if value is None or value == "--":
        return ""
    return " ".join(str(value).split())[:limit]


def run(args, timeout=4):
    # Files prevent unbounded pipes from collecting a broken CLI's output in RAM.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            result = subprocess.run(args, stdout=out, stderr=err, timeout=timeout,
                                    env={**os.environ, "LC_ALL": "C"}, check=False)
        except FileNotFoundError:
            raise Failure(f"Install {args[0]} to use Omacell.", "missing-dependency")
        except subprocess.TimeoutExpired:
            raise Failure(f"{args[0]} did not respond in time.", "timeout")
        out.seek(0)
        err.seek(0)
        data = out.read(LIMIT + 1)
        error = err.read(1024).decode("utf-8", "replace")
        if len(data) > LIMIT:
            raise Failure(f"{args[0]} returned too much data.")
        if result.returncode:
            message = clean(error, 360) or f"{args[0]} failed ({result.returncode})."
            denied = any(word in message.lower() for word in ("not authorized", "permission", "accessdenied"))
            raise Failure(message, "permission-denied" if denied else "error")
        return data.decode("utf-8", "replace").strip()


def document(args):
    try:
        data = json.loads(run(args))
    except (ValueError, TypeError):
        raise Failure(f"{args[0]} returned invalid JSON.")
    if not isinstance(data, (dict, list)):
        raise Failure(f"{args[0]} returned an invalid response.")
    return data


def fields(line):
    """Decode nmcli's escaped terse fields, including colons and backslashes."""
    result, part, escaped = [], "", False
    for char in line:
        if escaped:
            part += char
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            result.append(part)
            part = ""
        else:
            part += char
    result.append(part + ("\\" if escaped else ""))
    return result


def properties(text):
    result = {}
    for line in text.splitlines():
        row = fields(line)
        if len(row) >= 2:
            key = re.sub(r"\[\d+\]$", "", row[0])
            result.setdefault(key, []).append(":".join(row[1:]))
    return result


def first(data, key):
    return clean(data.get(key, [""])[0])


def profiles():
    rows = run(["nmcli", "-t", "-f", "UUID,TYPE,NAME", "connection", "show"])
    result = []
    for line in rows.splitlines():
        row = fields(line)
        if len(row) == 3 and row[1] == "gsm" and UUID.fullmatch(row[0]):
            result.append({"uuid": row[0], "name": clean(row[2])})
    return result[:32]


def snapshot():
    status = {"phase": "ready", "error": "", "warnings": [], "present": False,
              "radio": False, "hardware": False, "connected": False, "profiles": [],
              "signal": None, "gps": "unknown", "updated": int(time.time())}
    try:
        radio = fields(run(["nmcli", "-t", "-f", "WWAN,WWAN-HW", "radio"]))
        if (len(radio) != 2 or radio[0] not in ("enabled", "disabled")
                or radio[1] not in ("enabled", "disabled", "missing")):
            raise Failure("NetworkManager returned an invalid radio state.")
        status.update(radio=radio[0] == "enabled", hardware=radio[1] == "enabled")
        status["profiles"] = profiles()
        devices = [fields(row) for row in run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device", "status"]).splitlines()]
        devices = [row for row in devices if len(row) == 3 and row[1] == "gsm"]
        devices.sort(key=lambda row: row[2] != "connected")
        dev = devices[0][0] if devices else ""
        status["device"] = dev
        if dev:
            props = properties(run(["nmcli", "-t", "-f",
                "GENERAL.STATE,GENERAL.CONNECTION,GENERAL.CON-UUID,GENERAL.IP-IFACE,GENERAL.METERED,IP4.ADDRESS,IP4.GATEWAY,IP4.DNS,IP6.ADDRESS",
                "device", "show", dev]))
            status.update(connected=first(props, "GENERAL.STATE").startswith("100 "),
                          connection=first(props, "GENERAL.CONNECTION"), uuid=first(props, "GENERAL.CON-UUID"),
                          interface=first(props, "GENERAL.IP-IFACE"), metered=first(props, "GENERAL.METERED"),
                          address=first(props, "IP4.ADDRESS") or first(props, "IP6.ADDRESS"),
                          gateway=first(props, "IP4.GATEWAY"), dns=", ".join(props.get("IP4.DNS", []))[:160])
        uuid = status.get("uuid", "")
        if UUID.fullmatch(uuid):
            status["apn"] = clean(run(["nmcli", "-g", "gsm.apn", "connection", "show", "uuid", uuid]))
        listing = document(["mmcli", "-L", "-J"])
        paths = listing.get("modem-list", []) if isinstance(listing, dict) else []
        paths = [p for p in paths if isinstance(p, str) and MODEM.fullmatch(p)]
        if not paths:
            status["phase"] = "no-modem"
            return status
        modem = None
        for path in paths[:8]:
            candidate = document(["mmcli", "-m", path, "-J"]).get("modem", {})
            if not modem:
                modem = candidate
            if candidate.get("generic", {}).get("primary-port") == dev:
                modem = candidate
                break
        generic = modem.get("generic", {})
        network = modem.get("3gpp", {})
        status.update(present=True, modem=clean(modem.get("dbus-path")),
                      model=clean(generic.get("model")), carrier=clean(network.get("operator-name")),
                      registration=clean(network.get("registration-state")),
                      state=clean(generic.get("state")), failure=clean(generic.get("state-failed-reason")),
                      slot=clean(generic.get("primary-sim-slot")),
                      technology=", ".join(generic.get("access-technologies", []))[:80].upper(),
                      lock=clean(generic.get("unlock-required")))
        try:
            signal = int(generic.get("signal-quality", {}).get("value", ""))
            status["signal"] = max(0, min(100, signal))
            status["signalRecent"] = generic.get("signal-quality", {}).get("recent") == "yes"
        except (ValueError, TypeError):
            pass
        try:
            location = document(["mmcli", "-m", status["modem"], "--location-status", "-J"])["modem"]["location"]
            supported = set(location.get("capabilities", [])) & {"gps-raw", "gps-nmea"}
            active = set(location.get("enabled", [])) & {"gps-raw", "gps-nmea"}
            status["gps"] = "enabled" if active else ("disabled" if supported else "unsupported")
        except (Failure, KeyError, TypeError) as error:
            status["warnings"].append("GPS status is unavailable.")
        iface = status.get("interface", "")
        if re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", iface):
            for key, filename in (("rx", "rx_bytes"), ("tx", "tx_bytes")):
                try:
                    status[key] = int(Path(f"/sys/class/net/{iface}/statistics/{filename}").read_text())
                except (OSError, ValueError):
                    pass
        try:
            routes = document(["ip", "-j", "-4", "route", "show", "default"])
            routes = sorted(routes, key=lambda row: row.get("metric", 0))
            status["preferred"] = bool(iface and routes and routes[0].get("dev") == iface)
        except (Failure, TypeError, AttributeError):
            status["preferred"] = None
        if radio[1] == "missing":
            status["phase"] = "no-modem"
        elif not status["hardware"]:
            status["phase"] = "blocked"
        elif not status["radio"]:
            status["phase"] = "off"
        elif status["state"] == "locked":
            status["phase"] = "locked"
        elif status["state"] == "failed":
            status["phase"] = "failed"
        elif status["connected"]:
            status["phase"] = "connected"
        elif status["state"] in ("enabling", "searching", "connecting", "disconnecting"):
            status["phase"] = "connecting"
    except Failure as error:
        status.update(phase=error.kind, error=str(error))
    return status


def enable_connected_gps(modem):
    if not MODEM.fullmatch(modem):
        raise Failure("Select a connected modem before enabling GPS.")
    status = snapshot()
    if status.get("modem") != modem:
        raise Failure("The selected modem changed. Open the GPS confirmation again.")
    if not status.get("connected") or not status.get("radio"):
        return
    if status.get("gps") in ("enabled", "unsupported"):
        return
    location = document(["mmcli", "-m", modem, "--location-status", "-J"])["modem"]["location"]
    supported = set(location.get("capabilities", [])) & {"gps-raw", "gps-nmea"}
    active = set(location.get("enabled", []))
    # A different app can enable GPS between the snapshot and this fresh read.
    if active & {"gps-raw", "gps-nmea"}:
        return
    flags = ["--location-enable-" + mode for mode in sorted(supported - active)]
    if flags:
        try:
            run(["mmcli", "-m", modem] + flags, 20)
        except Failure as error:
            raise Failure("GPS could not be enabled: " + str(error))


def disable_connected_gps(modem):
    if not MODEM.fullmatch(modem):
        raise Failure("Select a connected modem before disabling GPS.")
    status = snapshot()
    if status.get("modem") != modem:
        raise Failure("The selected modem changed. Open the GPS confirmation again.")
    location = document(["mmcli", "-m", modem, "--location-status", "-J"])["modem"]["location"]
    active = set(location.get("enabled", [])) & {"gps-raw", "gps-nmea"}
    if active:
        flags = ["--location-disable-" + mode for mode in sorted(active)]
        try:
            run(["mmcli", "-m", modem] + flags, 20)
        except Failure as error:
            raise Failure("GPS could not be disabled: " + str(error))


def action(name, uuid="", confirmed=False):
    if name in ("gps-enable", "gps-disable"):
        if confirmed is not True:
            raise Failure("Confirm the modem GPS change before continuing.")
        (enable_connected_gps if name == "gps-enable" else disable_connected_gps)(uuid)
        return
    if name in ("radio-on", "radio-off"):
        run(["nmcli", "--wait", "10", "radio", "wwan", "on" if name == "radio-on" else "off"], 12)
        return
    if name not in ("connect", "disconnect"):
        raise Failure("Unknown cellular action.")
    if not UUID.fullmatch(uuid) or uuid not in {p["uuid"] for p in profiles()}:
        raise Failure("Select a saved mobile connection.")
    # The UUID must belong to GSM. Wi-Fi and VPN profiles cannot reach this command.
    run(["nmcli", "--wait", "35", "connection", "up" if name == "connect" else "down", "uuid", uuid], 38)


def main():
    import network
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("status", "gps-enable", "gps-disable", "radio-on", "radio-off", "connect", "disconnect", "profile-get", "profile-save", "profile-delete", "hotspot-start", "hotspot-stop"))
    parser.add_argument("uuid", nargs="?", default="")
    args = parser.parse_args()
    try:
        if args.command == "status":
            result = snapshot()
            result["hotspot"] = network.hotspot_status()
        elif args.command in ("gps-enable", "gps-disable"):
            # Old loaded services call this without a modem or stdin payload.
            # Reject them before reading stdin, which can remain open in QML.
            if not MODEM.fullmatch(args.uuid):
                raise Failure("Open Enable modem GPS and confirm the selected modem.")
            data = json.loads(sys.stdin.read(8193))
            action(args.command, args.uuid, confirmed=data.get("confirmed") if isinstance(data, dict) else False)
            result = {"ok": True}
        elif args.command in ("profile-save", "hotspot-start"):
            raw = sys.stdin.read(8193)
            if len(raw) > 8192:
                raise network.NetworkError("The form data is too long.")
            data = json.loads(raw)
            result = {"ok": True, **(network.profile_save(data) if args.command == "profile-save" else (network.hotspot_start(data) or {}))}
        elif args.command == "profile-get":
            result = {"ok": True, "profile": network.profile_get(args.uuid)}
        elif args.command == "profile-delete":
            network.profile_delete(args.uuid)
            result = {"ok": True}
        elif args.command == "hotspot-stop":
            network.hotspot_stop()
            result = {"ok": True}
        else:
            action(args.command, args.uuid)
            result = {"ok": True}
    except network.NetworkError as error:
        result = {"ok": False, "error": str(error), "phase": "error"}
    except Failure as error:
        result = {"ok": False, "error": str(error), "phase": error.kind}
    except Exception:
        result = {"ok": False, "error": "The action failed. Check NetworkManager permissions and the supplied connection details.", "phase": "error"}
    print(json.dumps(result, ensure_ascii=True))
    return 1 if result.get("ok") is False else 0


if __name__ == "__main__":
    sys.exit(main())
