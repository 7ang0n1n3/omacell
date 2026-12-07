# Security

Omacell runs inside the unsandboxed Omarchy shell with the current user’s permissions.

Profile editing and hotspot control use libnm over D-Bus.
New passwords travel through standard input and D-Bus, never command arguments.
NetworkManager stores secrets under its existing policy.
The form clears its password when it closes.

The shared service launches `timeout`, `python3`, `nmcli`, `mmcli`, and `ip`.
It reads interface counters from `/sys/class/net`.
NetworkManager and ModemManager enforce their existing permission policies.
The plugin does not use `sudo`, `pkexec`, or a privileged helper.

Network commands use argument arrays.
Profile actions accept only UUIDs from saved GSM profiles.
The plugin never requests saved passwords or includes new passwords in its output.
It excludes SIM identifiers, phone numbers, and GPS coordinates from its output.
The status reader excludes those fields from ModemManager responses.
The UI displays external text as plain text or removes markup characters at shared component boundaries.

Status polling reads GPS state without changing location sources.
The Enable modem GPS action requires explicit confirmation for one connected modem.
The confirmation explains device activity and location availability to authorized apps.
The service sends one request and never retries or restores GPS automatically.
Existing enabled GPS sources remain unchanged. The plugin never disables location sources.
It does not request coordinates or download GPS assistance data.

The plugin makes no internet requests and writes no separate runtime database.
User actions change profiles, radio state, and connections through NetworkManager.
Profile deletion requires confirmation in the panel.
Hotspot control uses a dedicated UUID and ownership marker.
Hotspot sharing uses the default route and can disconnect the current Wi-Fi connection.
Removing the plugin leaves saved connections and the current radio state in place.

## Reporting

Use private vulnerability reporting if the repository host offers it.
Otherwise, open an issue that asks for a private reporting channel.
Do not include exploit details or sensitive data in that initial public issue.

Version 1.1.0 adds connection editing and hotspot control.
Local tests and marketplace scans do not constitute a security audit.
