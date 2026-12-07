# Omacell

The plugin controls mobile data from a panel beside the Network widget.

- ID: `io.github.7ang0n1n3.omacell`.
- Entry points: `BarWidget.qml` and `Service.qml`.
- Each widget owns its panel and keyboard selection.
- One service owns polling, command serialization, and status for all monitors.
- NetworkManager owns saved connections, authentication, and the radio state.
- Dependencies: Omarchy, Python 3, NetworkManager, ModemManager, iproute2, python-gobject, and libnm.
- The helper uses argument arrays for status commands and libnm for profile changes. It never requests saved passwords.
- No remote endpoints, automatic repairs, privileged helpers, or GPS coordinate collection.
- IPC exposes status, refresh, radioOn, radioOff, connectProfile, and disconnectProfile.
- Missing tools, missing modems, locked SIMs, radio blocks, and command failures remain distinct.
- Tests cover command boundaries, parser failures, state changes, and markup in display text.
- Removal stops polling. Saved connections and the current radio state remain in NetworkManager.
- SIM switching and traffic history remain outside this version.

The profile editor sends JSON through standard input to `omacell.py`.
`network.py` applies profile changes through libnm and D-Bus.
The service runs one operation at a time. Status refreshes never replace an open form.
New profiles stay inactive after save. Existing profiles retain fields outside the editor.
Blank passwords preserve stored credentials.

The hotspot uses a fixed UUID and an ownership marker.
It requires an active GSM connection and a Wi-Fi adapter with access-point support.
NetworkManager shares the default route, which can use another connection or a VPN.
The service waits for activation and reports failure before it closes the form.
Hotspot profiles never connect automatically.

The service enables supported GPS modes when it detects a connected modem with GPS disabled.
The helper rechecks the connection before it changes GPS. Failed attempts retry once a minute.
GPS automation does not request coordinates or download assistance data.
