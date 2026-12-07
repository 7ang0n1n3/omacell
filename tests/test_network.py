import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import network


class NetworkTests(unittest.TestCase):
    def test_profile_validation(self):
        good = dict(name="Nippon SIM", apn="m-air.jp", auth="chap")
        self.assertEqual(network.validated_profile(good)["auth"], "chap")
        for change in ({"apn":"bad;command"}, {"apn":"a..b"}, {"name":""},
                       {"uuid":"--help"}, {"auth":"invalid"}, {"auth":"unchanged"},
                       {"autoconnect":"yes"}, {"password":"x\n"}):
            with self.subTest(change=change), self.assertRaises(network.NetworkError):
                network.validated_profile({**good, **change})

    def test_hotspot_requires_confirmation_and_valid_password(self):
        good = dict(ssid="Example hotspot", password="fictional123", confirmed=True)
        self.assertEqual(network.validated_hotspot(good), ("Example hotspot", "fictional123"))
        for change in ({"confirmed":False}, {"password":"short"}, {"password":"é"*10},
                       {"ssid":"界"*32}, {"ssid":""}):
            with self.subTest(change=change), self.assertRaises(network.NetworkError):
                network.validated_hotspot({**good, **change})

    def test_only_gsm_profiles_can_be_edited_or_deleted(self):
        nm = Mock()
        nm.get_connection_by_uuid.return_value.get_connection_type.return_value = "802-11-wireless"
        with self.assertRaises(network.NetworkError):
            network.mobile(nm, network.HOTSPOT_UUID)
        nm.get_connection_by_uuid.assert_called_once()
        with self.assertRaises(network.NetworkError):
            network.mobile(nm, "--help")

    def test_profile_read_does_not_request_secrets(self):
        NM, _, _ = network.libraries()
        remote = Mock()
        remote.get_connection_type.return_value = "gsm"
        remote.get_setting_connection.return_value.get_metered.return_value = NM.Metered.YES
        remote.get_setting_ppp.return_value = None
        nm = Mock()
        nm.get_connection_by_uuid.return_value = remote
        with patch.object(network, "client", return_value=nm):
            result = network.profile_get(network.HOTSPOT_UUID)
        self.assertNotIn("password", result)
        remote.get_secrets_async.assert_not_called()

    def test_authentication_roundtrip(self):
        NM, _, _ = network.libraries()
        for auth, allowed in (("chap", ["chap"]), ("pap", ["pap"]), ("none", []), ("pap-chap", ["pap", "chap"])):
            ppp = NM.SettingPpp.new()
            for name in ("pap", "chap", "eap", "mschap", "mschapv2"):
                ppp.set_property("refuse-" + name, name not in allowed)
            self.assertEqual(network.auth_name(ppp), auth)

    def test_hotspot_refuses_without_mobile_connection(self):
        nm = Mock()
        nm.get_active_connections.return_value = []
        with patch.object(network, "client", return_value=nm), self.assertRaises(network.NetworkError):
            network.hotspot_start(dict(ssid="Example", password="fictional123", confirmed=True))
        nm.activate_connection_async.assert_not_called()

    def test_hotspot_writes_valid_secure_profile(self):
        NM, _, _ = network.libraries()
        nm = Mock()
        mobile = Mock()
        mobile.get_connection_type.return_value = "gsm"
        mobile.get_state.return_value = NM.ActiveConnectionState.ACTIVATED
        mobile.get_uuid.return_value = "11111111-1111-4111-8111-111111111111"
        nm.get_active_connections.return_value = [mobile]
        nm.get_connection_by_uuid.return_value = None
        device = Mock()
        device.get_mode.return_value = getattr(NM, "80211Mode").INFRA
        device.get_iface.return_value = "fictional0"
        active = Mock()
        active.get_state.return_value = NM.ActiveConnectionState.ACTIVATED
        with patch.object(network, "client", return_value=nm), patch.object(network, "wifi_devices", return_value=[device]), patch.object(network, "write_connection") as write, patch.object(network, "await_call", return_value=active):
            network.hotspot_start(dict(ssid="Example", password="fictional123", confirmed=True))
        connection = write.call_args.args[1]
        self.assertTrue(connection.verify())
        self.assertEqual(connection.get_setting_wireless_security().get_key_mgmt(), "wpa-psk")
        self.assertEqual(connection.get_setting_ip4_config().get_method(), "shared")
        self.assertFalse(connection.get_setting_connection().get_autoconnect())
        self.assertEqual(connection.get_setting(NM.SettingUser).get_data(network.MARKER), "1")

    def test_hotspot_collision_protects_other_profiles(self):
        nm = Mock()
        nm.get_connection_by_uuid.return_value.get_connection_type.return_value = "gsm"
        with self.assertRaises(network.NetworkError):
            network.owned_hotspot(nm)

    def test_stop_only_deactivates_owned_hotspot(self):
        nm = Mock()
        nm.get_connection_by_uuid.return_value = None
        other = Mock()
        other.get_uuid.return_value = "11111111-1111-4111-8111-111111111111"
        nm.get_active_connections.return_value = [other]
        with patch.object(network, "client", return_value=nm):
            network.hotspot_stop()
        nm.deactivate_connection_async.assert_not_called()


if __name__ == "__main__":
    unittest.main()
