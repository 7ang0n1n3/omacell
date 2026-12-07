# Cellular

Cellular adds a mobile radio switch and connection details to the Omarchy bar.
Its panel uses the same controls as the Network panel.

![Cellular panel with fictional SIM data](preview.png)

## Controls

- Click the bar icon to open the panel.
- Use the switch to turn the cellular radio on or off.
- Click a saved profile to connect or disconnect it.
- Press `T` for the radio or `R` to refresh.
- Use Tab or arrow keys to select an action.
- Press Enter or Space to activate the selected action.
- Press Escape to close the panel.

The panel shows the carrier, signal, network type, APN, IP address, DNS, and metering state.
It also shows modem details, interface traffic totals, and GPS enablement.
GPS enablement does not indicate a satellite fix.
The plugin does not collect coordinates.
On the tested EM120R-GL modem, turning the cellular radio off also disables GPS.
The plugin reports that state but does not automatically enable GPS again.

The switch controls all cellular radios through NetworkManager.
Turning the radio on lets NetworkManager activate profiles with automatic connection enabled.
The profile button disconnects that profile without turning the radio off.
Wi-Fi and VPN profiles cannot reach the connection controls.

The panel selects the active cellular device, or the first cellular device when none is connected.
The IPv4 route label compares default routes in the main routing table.
VPN policy routing can override that preference.
Traffic totals start when the kernel creates the interface. They are not billing totals.

## Requirements

The local target is Omarchy 4.6.0 with Quattro.

- Python 3, with no additional Python packages.
- NetworkManager with `nmcli` and permission to control mobile connections.
- ModemManager with `mmcli` and a supported modem.
- iproute2 and GNU coreutils, including `ip` and `timeout`.
- A saved mobile profile with the correct APN and authentication.

Node.js is required only for development tests.
The plugin does not install packages, store passwords, change APNs, unlock SIMs, or repair firmware.
Permission failures appear in the panel. The plugin does not request administrator access.

## Installation

After the public repository is available, run:

```bash
omarchy plugin add https://github.com/7ang0n1n3/cellular --enable
```

The repository URL is proposed for publication. It is not live yet.

## Local installation

From a committed checkout, run:

```bash
omarchy plugin add "$PWD" --enable --yes
omarchy bar move io.github.7ang0n1n3.cellular --after omarchy.network
```

Omarchy clones the checkout into its plugin directory.
Local source edits do not change the installed copy until you commit and update it.
This repository is local. No public download URL is available.

## Updates and removal

After you commit source changes, update the installed clone:

```bash
omarchy plugin update io.github.7ang0n1n3.cellular --yes
```

To remove the plugin, run:

```bash
omarchy plugin remove io.github.7ang0n1n3.cellular
```

Removal stops status polling and removes the widget.
NetworkManager retains saved profiles and the current radio state.

## Status service

One shared service reads local status every 15 seconds while the modem radio is on.
It reads status every 60 seconds when the modem is absent or the radio is off.
Opening the panel or completing an action requests a fresh reading.
Commands run one at a time with timeouts and bounded output.
The service makes no internet requests.

The `io.github.7ang0n1n3.cellular` IPC target supports these methods:

| Method | Result |
| --- | --- |
| `status` | JSON with current status, busy state, and error |
| `refresh` | Request a fresh reading |
| `radioOn` | Accept or reject a radio-on request |
| `radioOff` | Accept or reject a radio-off request |
| `connectProfile UUID` | Accept or reject a saved GSM profile request |
| `disconnectProfile UUID` | Accept or reject a saved GSM profile request |

An accepted action is asynchronous. Read `status` for its result.
The `io.github.7ang0n1n3.cellular.panel` target supports `open`, `close`, and `toggle`.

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

After publication, report reproducible problems at https://github.com/7ang0n1n3/cellular/issues.
Include the Omarchy version, modem model, and steps that cause the problem.
Remove phone numbers, SIM identifiers, coordinates, passwords, and private addresses from reports.
See `SECURITY.md` for the security reporting process.
