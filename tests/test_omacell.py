import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("omacell", ROOT / "omacell.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
SIM = "11111111-2222-3333-4444-555555555555"
WIFI = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
MODEM = "/org/freedesktop/ModemManager1/Modem/7"


class BackendTests(unittest.TestCase):
    def fixture(self, args, timeout=4):
        if args[:2] == ["nmcli", "--wait"]:
            self.actions.append(args)
            return ""
        if args[-1] == "radio":
            return "enabled:enabled"
        if args[-2:] == ["connection", "show"]:
            return f"{SIM}:gsm:Demo SIM\\: Tokyo\n{WIFI}:802-11-wireless:Home"
        if args[-2:] == ["device", "status"]:
            return "wwan0mbim0:gsm:connected\nwlan0:wifi:connected"
        if "device" in args:
            return f"GENERAL.STATE:100 (connected)\nGENERAL.CONNECTION:Demo SIM\\: Tokyo\nGENERAL.CON-UUID:{SIM}\nGENERAL.IP-IFACE:test-fixture\nGENERAL.METERED:yes\nIP4.ADDRESS[1]:192.0.2.2/30\nIP4.DNS[1]:192.0.2.53"
        if "gsm.apn" in args:
            return "demo.example"
        if "-L" in args:
            return json.dumps({"modem-list": [MODEM]})
        if "--location-status" in args:
            return json.dumps({"modem": {"location": {"capabilities": ["gps-raw"], "enabled": ["gps-raw"]}}})
        if args[0] == "mmcli":
            return json.dumps({"modem": {"dbus-path": MODEM,
                "generic": {"primary-port": "wwan0mbim0", "state": self.modem_state,
                    "signal-quality": {"value": "0", "recent": "yes"}, "model": "Demo modem",
                    "access-technologies": ["lte"], "unlock-required": "sim-pin2"},
                "3gpp": {"operator-name": '<img src="https://example.invalid">', "registration-state": "home"}}})
        if args[0] == "ip":
            return '[{"dev":"wlan0","metric":600},{"dev":"test-fixture","metric":700}]'
        self.fail(f"Unexpected command: {args}")

    def setUp(self):
        self.actions = []
        self.modem_state = "connected"

    def test_gps_enable_requires_explicit_confirmation(self):
        for confirmation in (False, None, "true", 1):
            with patch.object(c, "run") as run:
                with self.assertRaisesRegex(c.Failure, "Confirm the modem GPS change"):
                    c.action("gps-enable", MODEM, confirmed=confirmation)
                run.assert_not_called()

    def test_old_gps_command_fails_without_waiting_for_stdin(self):
        # Keep stdin open, as an older loaded QML service can do.
        with subprocess.Popen(["python3", str(ROOT / "omacell.py"), "gps-enable"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as process:
            try:
                self.assertEqual(process.wait(timeout=3), 1)
            finally:
                if process.poll() is None:
                    process.kill()
            output, _ = process.communicate()
        result = json.loads(output)
        self.assertFalse(result["ok"])
        self.assertIn("confirm the selected modem", result["error"])

    def test_gps_enable_rejects_changed_modem(self):
        with patch.object(c, "snapshot", return_value={"modem": MODEM + "1"}), patch.object(c, "run") as run:
            with self.assertRaisesRegex(c.Failure, "selected modem changed"):
                c.action("gps-enable", MODEM, confirmed=True)
            run.assert_not_called()

    def test_gps_enable_preserves_sources_enabled_since_snapshot(self):
        state = {"connected": True, "radio": True, "gps": "disabled", "modem": MODEM}
        for enabled in (["gps-raw"], ["gps-nmea"], ["gps-raw", "3gpp-lac-ci"]):
            data = {"modem": {"location": {"capabilities": ["gps-raw", "gps-nmea"], "enabled": enabled}}}
            with patch.object(c, "snapshot", return_value=state), patch.object(c, "document", return_value=data), patch.object(c, "run") as run:
                c.action("gps-enable", MODEM, confirmed=True)
                run.assert_not_called()

    def test_status_is_read_only_with_gps_disabled_or_enabled(self):
        for enabled in ([], ["gps-raw"], ["gps-nmea", "3gpp-lac-ci"]):
            commands = []
            def respond(args, timeout=4):
                commands.append(args)
                if "--location-status" in args:
                    return json.dumps({"modem": {"location": {"capabilities": ["gps-raw", "gps-nmea"], "enabled": enabled}}})
                return self.fixture(args, timeout)
            with patch.object(c, "run", side_effect=respond):
                for _ in range(3):
                    result = c.snapshot()
                    self.assertEqual(result["gps"], "enabled" if enabled else "disabled")
            self.assertFalse(self.actions)
            self.assertFalse(any("--location-enable" in arg or "--location-disable" in arg for cmd in commands for arg in cmd))

    def test_gps_disable_requires_confirmation(self):
        with patch.object(c, "run") as run:
            with self.assertRaisesRegex(c.Failure, "Confirm"):
                c.action("gps-disable", MODEM)
            run.assert_not_called()

    def test_gps_disable_only_disables_gps_sources(self):
        state = {"connected": True, "radio": True, "gps": "enabled", "modem": MODEM}
        data = {"modem": {"location": {"capabilities": ["gps-raw", "gps-nmea", "3gpp-lac-ci"], "enabled": ["gps-nmea", "gps-raw", "3gpp-lac-ci"]}}}
        with patch.object(c, "snapshot", return_value=state), patch.object(c, "document", return_value=data), patch.object(c, "run") as run:
            c.action("gps-disable", MODEM, confirmed=True)
            run.assert_called_once_with(["mmcli", "-m", MODEM, "--location-disable-gps-nmea", "--location-disable-gps-raw"], 20)

    def test_gps_disable_rejects_stale_modem_and_preserves_other_sources(self):
        state = {"connected": True, "radio": True, "gps": "enabled", "modem": MODEM}
        data = {"modem": {"location": {"capabilities": ["gps-raw"], "enabled": ["3gpp-lac-ci"]}}}
        with patch.object(c, "snapshot", return_value={**state, "modem": MODEM + "1"}), patch.object(c, "document") as doc, patch.object(c, "run") as run:
            with self.assertRaisesRegex(c.Failure, "modem changed"):
                c.action("gps-disable", MODEM, confirmed=True)
            doc.assert_not_called(); run.assert_not_called()
        with patch.object(c, "snapshot", return_value=state), patch.object(c, "document", return_value=data), patch.object(c, "run") as run:
            c.action("gps-disable", MODEM, confirmed=True)
            run.assert_not_called()

    def test_gps_enable_requires_connected_radio(self):
        for state in ({"connected": False, "radio": True}, {"connected": True, "radio": False},
                      {"connected": True, "radio": True, "gps": "enabled"},
                      {"connected": True, "radio": True, "gps": "unsupported"}):
            with patch.object(c, "snapshot", return_value={**state, "modem": MODEM}), patch.object(c, "run") as run:
                c.action("gps-enable", MODEM, confirmed=True)
                run.assert_not_called()

    def test_gps_enable_uses_supported_modes_and_preserves_other_sources(self):
        state = {"connected": True, "radio": True, "gps": "disabled", "modem": MODEM}
        data = {"modem": {"location": {"capabilities": ["gps-raw", "gps-nmea", "3gpp-lac-ci"], "enabled": ["3gpp-lac-ci"]}}}
        with patch.object(c, "snapshot", return_value=state), patch.object(c, "document", return_value=data), patch.object(c, "run") as run:
            c.action("gps-enable", MODEM, confirmed=True)
            run.assert_called_once_with(["mmcli", "-m", MODEM, "--location-enable-gps-nmea", "--location-enable-gps-raw"], 20)

    def test_gps_enable_failure_is_visible(self):
        state = {"connected": True, "radio": True, "gps": "disabled", "modem": MODEM}
        data = {"modem": {"location": {"capabilities": ["gps-raw"], "enabled": []}}}
        with patch.object(c, "snapshot", return_value=state), patch.object(c, "document", return_value=data), patch.object(c, "run", side_effect=c.Failure("permission denied")):
            with self.assertRaisesRegex(c.Failure, "GPS could not be enabled"):
                c.action("gps-enable", MODEM, confirmed=True)

    def test_nmcli_escaping(self):
        self.assertEqual(c.fields(r"name:SIM\: Tokyo\\test"), ["name", "SIM: Tokyo\\test"])

    def test_success_does_not_treat_pin2_as_sim_lock(self):
        with patch.object(c, "run", side_effect=self.fixture):
            result = c.snapshot()
        self.assertEqual(result["phase"], "connected")
        self.assertEqual(result["signal"], 0)
        self.assertEqual(result["gps"], "enabled")
        self.assertFalse(result["preferred"])
        self.assertEqual(result["profiles"], [{"uuid": SIM, "name": "Demo SIM: Tokyo"}])
        self.assertEqual(result["apn"], "demo.example")
        self.assertNotIn("imei", json.dumps(result))

    def test_sim_pin_lock_is_distinct(self):
        self.modem_state = "locked"
        with patch.object(c, "run", side_effect=self.fixture):
            self.assertEqual(c.snapshot()["phase"], "locked")

    def test_modem_failure_is_distinct(self):
        self.modem_state = "failed"
        with patch.object(c, "run", side_effect=self.fixture):
            self.assertEqual(c.snapshot()["phase"], "failed")

    def test_radio_off(self):
        with patch.object(c, "run", side_effect=lambda args, timeout=4: "disabled:enabled" if args[-1] == "radio" else self.fixture(args)):
            result = c.snapshot()
        self.assertEqual(result["phase"], "off")
        self.assertFalse(result["radio"])

    def test_hardware_block(self):
        with patch.object(c, "run", side_effect=lambda args, timeout=4: "enabled:disabled" if args[-1] == "radio" else self.fixture(args)):
            self.assertEqual(c.snapshot()["phase"], "blocked")

    def test_no_modem(self):
        with patch.object(c, "run", side_effect=lambda args, timeout=4: '{"modem-list":[]}' if "-L" in args else self.fixture(args)):
            self.assertEqual(c.snapshot()["phase"], "no-modem")

    def test_missing_radio_keeps_profiles_and_recovers(self):
        for radio in ("enabled:missing", "disabled:missing"):
            def respond(args, timeout=4):
                if args[-1] == "radio":
                    return radio
                if "-L" in args:
                    return '{"modem-list":[]}'
                if args[-2:] == ["device", "status"]:
                    return "wlan0:wifi:connected"
                return self.fixture(args, timeout)
            with patch.object(c, "run", side_effect=respond):
                status = c.snapshot()
            self.assertEqual(status["phase"], "no-modem")
            self.assertEqual(status["error"], "")
            self.assertEqual(status["radio"], radio.startswith("enabled:"))
            self.assertFalse(status["hardware"])
            self.assertFalse(status["present"])
            self.assertEqual(len(status["profiles"]), 1)
        with patch.object(c, "run", side_effect=self.fixture):
            self.assertEqual(c.snapshot()["phase"], "connected")
        self.assertEqual(self.actions, [])

    def test_missing_radio_during_modem_discovery_is_not_blocked(self):
        with patch.object(c, "run", side_effect=lambda args, timeout=4:
                          "enabled:missing" if args[-1] == "radio" else self.fixture(args, timeout)):
            self.assertEqual(c.snapshot()["phase"], "no-modem")

    def test_invalid_radio_output_is_rejected(self):
        for radio in ("", "enabled", "enabled:unknown", "missing:enabled", "enabled:enabled:extra"):
            with patch.object(c, "run", return_value=radio):
                self.assertEqual(c.snapshot()["phase"], "error")

    def test_bad_json(self):
        with patch.object(c, "run", side_effect=lambda args, timeout=4: "bad" if "-L" in args else self.fixture(args)):
            self.assertEqual(c.snapshot()["phase"], "error")

    def test_missing_dependency(self):
        with patch.object(c, "run", side_effect=c.Failure("Missing nmcli", "missing-dependency")):
            self.assertEqual(c.snapshot()["phase"], "missing-dependency")

    def test_gps_failure_does_not_hide_working_connection(self):
        def respond(args, timeout=4):
            if "--location-status" in args:
                raise c.Failure("GPS is unavailable")
            return self.fixture(args)
        with patch.object(c, "run", side_effect=respond):
            result = c.snapshot()
        self.assertTrue(result["connected"])
        self.assertEqual(result["gps"], "unknown")

    def test_no_saved_profiles(self):
        with patch.object(c, "run", side_effect=lambda args, timeout=4: "" if args[-2:] == ["connection", "show"] else self.fixture(args)):
            self.assertEqual(c.snapshot()["profiles"], [])

    def test_only_gsm_uuid_can_connect_or_disconnect(self):
        with patch.object(c, "run", side_effect=self.fixture):
            for action in ("connect", "disconnect"):
                for invalid in (WIFI, "; reboot", "--help", "", "$(touch /tmp/unsafe)"):
                    with self.assertRaises(c.Failure):
                        c.action(action, invalid)
        self.assertEqual(self.actions, [])

    def test_connect_and_disconnect_are_fixed_arrays(self):
        with patch.object(c, "run", side_effect=self.fixture):
            c.action("connect", SIM)
            c.action("disconnect", SIM)
        self.assertEqual(self.actions, [["nmcli", "--wait", "35", "connection", mode, "uuid", SIM] for mode in ("up", "down")])

    def test_radio_never_changes_wifi(self):
        with patch.object(c, "run", side_effect=self.fixture):
            c.action("radio-off")
            c.action("radio-on")
        self.assertEqual(self.actions, [["nmcli", "--wait", "10", "radio", "wwan", mode] for mode in ("off", "on")])

    def test_timeout_is_reported(self):
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("nmcli", 4)):
            with self.assertRaises(c.Failure) as error:
                c.run(["nmcli"])
        self.assertEqual(error.exception.kind, "timeout")

    def test_missing_executable_is_reported(self):
        with patch.object(subprocess, "run", side_effect=FileNotFoundError()):
            with self.assertRaises(c.Failure) as error:
                c.run(["nmcli"])
        self.assertEqual(error.exception.kind, "missing-dependency")

    def test_empty_command_failure(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaisesRegex(c.Failure, "failed"):
                c.run(["nmcli"])

    def test_unknown_action(self):
        with self.assertRaises(c.Failure):
            c.action("reboot")


if __name__ == "__main__":
    unittest.main()
