# Security

Cellular runs inside the unsandboxed Omarchy shell with the current user’s permissions.

The shared service launches `timeout`, `python3`, `nmcli`, `mmcli`, and `ip`.
It reads interface counters from `/sys/class/net`.
NetworkManager and ModemManager enforce their existing permission policies.
The plugin does not use `sudo`, `pkexec`, or a privileged helper.

Network commands use argument arrays.
Profile actions accept only UUIDs from saved GSM profiles.
The plugin does not read passwords, SIM identifiers, phone numbers, or GPS coordinates into its output.
The status reader excludes those fields from ModemManager responses.
The UI displays external text as plain text or removes markup characters at shared component boundaries.

The plugin makes no internet requests and writes no separate runtime database.
User actions change the radio or connection state through NetworkManager.
Removing the plugin leaves saved connections and the current radio state in place.

## Reporting

After publication, use GitHub private vulnerability reporting if the repository offers it.
Otherwise, open an issue that asks for a private reporting channel.
Do not include exploit details or sensitive data in that initial public issue.

Version 1.0.0 is the initial supported release.
Local tests and marketplace scans do not constitute a security audit.
