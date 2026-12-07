# Omacell

Omacell adds a mobile radio switch and connection details to the Omarchy bar.
Its panel uses the same controls as the Network panel.

![Omacell panel with fictional SIM data](preview.png)

[View all screens](docs/screenshots/README.md).

## Controls

- Click the bar icon to open the panel.
- Use the switch to turn the cellular radio on or off.
- Click a saved profile to connect or disconnect it.
- Use Add connection, Edit, or Delete to manage mobile profiles.
- Use Wi-Fi hotspot to share an internet connection.
- Press `T` for the radio or `R` to refresh.
- Use Tab or arrow keys to select an action.
- Press Enter or Space to activate the selected action.
- Press Escape to close the panel.

The panel shows the carrier, signal, network type, APN, IP address, DNS, and metering state.
It also shows modem details, interface traffic totals, and GPS enablement.
GPS enablement does not indicate a satellite fix.
The plugin does not collect coordinates.
On the tested EM120R-GL modem, turning the cellular radio off also disables GPS.
Status polling never enables or disables GPS.
Use Enable modem GPS… or Disable modem GPS… to change GPS location sources.
Both actions ask for confirmation.
Disabling GPS turns off GPS raw and NMEA only and preserves other location sources.
This activates supported GPS location sources and makes location data available to authorized apps.
GPS can stay enabled for the modem session.
Status polling never changes GPS.
Omacell does not retry or restore GPS after reconnection or an external change.

The switch controls all cellular radios through NetworkManager.
Turning the radio on lets NetworkManager activate profiles with automatic connection enabled.
The profile button disconnects that profile without turning the radio off.
Wi-Fi and VPN profiles cannot reach the connection controls.

The panel selects the active cellular device, or the first cellular device when none is connected.
The IPv4 route label compares default routes in the main routing table.
VPN policy routing can override that preference.
Traffic totals start when the kernel creates the interface. They are not billing totals.

## Connections and sharing

An APN is the mobile provider address for data access.
Use Add connection to enter its name, APN, authentication method, and optional credentials.
For Nippon SIM, use `m-air.jp` and CHAP.
You can also set metering and automatic connection.

Edit works while the cellular radio is off.
A blank password keeps the saved password.
Saving does not reconnect an active profile. Changes apply on its next connection.
Delete asks for confirmation. Deleting an active profile disconnects mobile data.
These controls accept GSM profiles only.

Connect mobile data before you start Wi-Fi sharing.
Starting a hotspot can disconnect the laptop from its current Wi-Fi network.
The start form shows this warning before it applies changes.
Enter a Wi-Fi name and a password with 8 to 63 ASCII characters.

NetworkManager shares the current default internet route.
A VPN or another connection can take priority over mobile data.
Connected devices can consume your mobile allowance.
Stop hotspot stops only the hotspot that Omacell owns.
The saved hotspot never connects automatically.
Reconnect your previous Wi-Fi network if NetworkManager does not restore it.

Omacell replaces the mobile controls and hotspot features of `galza.wwan`.
To use one mobile widget, disable that plugin with `omarchy plugin disable galza.wwan`.
Cellmate controls the battery and remains separate.

## Requirements

The local target is Omarchy 4.6.0 with Quattro.

- Python 3, python-gobject, and libnm.
- NetworkManager with `nmcli` and permission to control mobile connections.
- ModemManager with `mmcli` and a supported modem.
- iproute2 and GNU coreutils, including `ip` and `timeout`.
- A SIM with the correct APN and authentication.
- A Wi-Fi adapter with access-point support for hotspot sharing.

Node.js is required only for development tests.
NetworkManager stores connection passwords. The plugin does not install packages, unlock SIMs, or repair firmware.
Permission failures appear in the panel. The plugin does not request administrator access.

## Installation

Run:

```bash
omarchy plugin add https://github.tangonine.net/OMARCHY/omacell --enable
```

## Local installation

From a committed checkout, run:

```bash
omarchy plugin add "$PWD" --enable --yes
omarchy bar move io.github.7ang0n1n3.omacell --after omarchy.network
```

Omarchy clones the checkout into its plugin directory.
Local source edits do not change the installed copy until you commit and update it.
The public repository is https://github.tangonine.net/OMARCHY/omacell.

## Updates and removal

After you commit source changes, update the installed clone:

```bash
omarchy plugin update io.github.7ang0n1n3.omacell --yes
```

To remove the plugin, run:

```bash
omarchy plugin remove io.github.7ang0n1n3.omacell
```

Removal stops status polling and removes the widget.
NetworkManager retains saved profiles and the current radio state.

## Status service

One shared service reads local status every 15 seconds while the modem radio is on.
It reads status every 60 seconds when the modem is absent or the radio is off.
Opening the panel or completing an action requests a fresh reading.
Commands run one at a time with timeouts and bounded output.
The service makes no internet requests.

The `io.github.7ang0n1n3.omacell` IPC target supports these methods:

| Method | Result |
| --- | --- |
| `status` | JSON with current status, busy state, and error |
| `refresh` | Request a fresh reading |
| `radioOn` | Accept or reject a radio-on request |
| `radioOff` | Accept or reject a radio-off request |
| `connectProfile UUID` | Accept or reject a saved GSM profile request |
| `disconnectProfile UUID` | Accept or reject a saved GSM profile request |

An accepted action is asynchronous. Read `status` for its result.
The `io.github.7ang0n1n3.omacell.panel` target supports `open`, `close`, and `toggle`.

## Development

From this checkout, run:

```bash
./tests/run
omarchy plugin validate .
```

Tests cover escaped names, missing tools, failed reads, blocked radios, SIM locks, zero signal, and command boundaries.
JavaScript tests cover malformed status data, fixture states, traffic units, and markup in shared UI components.
All demo fixtures use fictional names, addresses, and identifiers.

For a bar preview with the display on, run:

```bash
omarchy agent look plugin "$PWD"
```

The preview tool needs an active Wayland display because this widget includes a popup panel.
For the full panel preview with fictional data, run `python3 demo/screenshot.py`.
The capture uses Omarchy’s preview tool and does not modify the installed plugin or network state.
See `VALIDATION.md` for the tests completed on the local machine.

## License

MIT. Copyright 2026 tangonine.

## Support

Report reproducible problems at https://github.tangonine.net/OMARCHY/omacell/issues.
Include the Omarchy version, modem model, and steps that cause the problem.
Remove phone numbers, SIM identifiers, coordinates, passwords, and private addresses from reports.
See `SECURITY.md` for the security reporting process.
