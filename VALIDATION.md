# Local validation

Date: 2026-12-07. Target: Omarchy 4.6.0-1, Quickshell, Quectel EM120R-GL.
Implementation commit: `350b234`.

| Test | Result |
| --- | --- |
| `./tests/run` | Pass: 18 Python tests, JavaScript model tests, fictional fixtures, and manifest validation |
| Toolkit `validate_plugin.py --security omacell` | Pass with the expected process-execution review notice |
| `omarchy plugin validate omacell` | Pass |
| Qt 6 `qmlformat --normalize` on both QML files | Pass: both files parse |
| Installation from a committed local Git checkout | Pass |
| Shared service status and panel IPC | Pass |
| Radio off through plugin IPC | Pass: cellular disconnected and Wi-Fi stayed connected |
| Radio on through plugin IPC | Pass: the saved mobile profile reconnected |
| Disconnect profile through plugin IPC | Pass: the radio stayed enabled |
| Connect profile through plugin IPC | Pass |
| HTTPS request bound to `wwan0` | Pass: HTTP 200 |
| Disable and enable configuration | Pass: enabled beside `omarchy.network` at completion |
| GPS state after the radio test | Restored to enabled |
| Shell log review | No Omacell QML errors. Quickshell logged its external-module-path warning. |
| Visual preview | Blocked: both displays were off |

The add and enable commands each reported an IPC timeout after they changed the configuration.
Subsequent service calls and discovery confirmed that Omacell loaded and remained enabled.

The test did not wake the displays or start another desktop shell.
Pointer behavior, popup appearance, vertical layout, and multi-monitor appearance still need visual inspection.
No screenshot or GPS satellite fix is claimed.

The tests restored the mobile connection and GPS enablement.
Saved profiles, APNs, authentication, Wi-Fi, and other widgets remained in place.

## Version 1.0.0 preparation

Later on 2026-12-07, both displays were on and the desktop was unlocked.
The official `omarchy agent look plugin` tool rendered the bar widget without reported QML errors.
The reproducible `python3 demo/screenshot.py` command captured the popup from a temporary source copy with fictional data.
The resulting root `preview.png` was inspected for readable labels, complete content, and intact controls.
The final capture command did not modify the installed plugin, desktop configuration, or network state.

Earlier capture attempts temporarily changed the installed entry point and encountered stale module loading.
Those attempts restored the original files. The installed Git tree was clean afterward.
The retained capture script uses the official preview tool instead.

Qt 6 `qmllint` exited 0 for both QML files after a temporary import root mapped `qs` to the installed Omarchy shell.
Warnings remain for dynamic Omarchy properties, delegate access, and JavaScript variable scope.
The test suite and both manifest validators passed after the release metadata changes.

The public repository is https://github.tangonine.net/OMARCHY/omacell.
Release tags and marketplace approval remain pending.
Automated repository workflows are disabled. Run `./tests/run` locally.
Vertical and multi-monitor interaction tests remain outside the recorded visual scope.

## Project rename

The unpublished project was renamed to Omacell on 2026-12-07.
The source folder is `omacell`, and the plugin ID is `io.github.7ang0n1n3.omacell`.
The helper is `omacell.py`, and the Python tests are in `tests/test_omacell.py`.
The initial release version remains 1.0.0.
The renamed test suite and official manifest validation passed.
The preview was regenerated from fictional data with the Omacell title.

## Version 1.1.0

Date: 2026-12-07. Target: Omarchy 4.6.0-1, libnm 1.58.

- `./tests/run` passes 27 Python tests, JavaScript tests, and both manifest validators.
- A disposable GSM profile passed live create, read, edit, and delete tests.
- A blank password preserved the disposable profile password. The profile stayed inactive.
- Simulated hotspot tests cover confirmation, password rules, mobile prerequisites, ownership, and WPA profile construction.
- The supported preview tool renders the main panel, profile editor, and hotspot form with fictional data.

Hotspot activation was not tested on the live adapter because it interrupts the current Wi-Fi connection.
The current SIM profile and radio state remain unchanged.
The tests removed all disposable connections.

Qt 6 `qmllint` exits 0 for all three QML files, with warnings for dynamic Omarchy properties.
The installed service returns hotspot availability and the existing Nippon SIM profile without errors.
The duplicate `galza.wwan` plugin is disabled. Omacell, Network, and Cellmate remain on the bar.
The installed clone is version 1.1.0. The source is pushed to the configured repository.

## Version 1.1.1

The preview exercises the profile form Cancel signal before it captures the main panel.
The panel returns to its original height with no empty editor space.
Run `python3 demo/screenshot.py --editor profile --cancel-editor --out /tmp/omacell-cancel.png` to repeat this test.
All 27 Python tests, JavaScript tests, and manifest validation pass.

## Version 1.2.0

All 30 Python tests, JavaScript tests, and manifest validation pass.
Qt 6 `qmllint` exits 0 for the updated service.
The live test disabled GPS while mobile data stayed connected.
Omacell automatically restored GPS raw and NMEA modes after its next status refresh.
ModemManager confirmed both modes enabled. The service reported no error.
The test did not read coordinates or interrupt the mobile connection.

## Vertical bar compatibility

Date: 2026-12-07. Source: `e03449e` plus the vertical geometry change in `BarWidget.qml`.
Target: Omarchy 4.6.0-1 and Qt 6.12.1.
The widget reads `vertical` and `barSize` from the installed `PluginBarApi.qml` contract.
It uses the bar thickness for vertical width and horizontal height.
The icon button supplies the other dimension and keeps the icon centered.

The installed package lacks `docs/omarchy-shell.md`.
The review used that document from the upstream `v4.6.0` tag instead.

| Command | Result |
| --- | --- |
| `omarchy plugin validate "$PLUGIN_DIR"` | Exit 0 for the source and installed clone |
| `qmllint -I "$OMARCHY_PATH/shell" "$PLUGIN_DIR"/*.qml` | Exit 0, zero errors, 108 warnings including unresolved `qs` imports |
| The same lint command with an additional temporary import root mapping `qs` to the installed shell | Exit 0, zero errors, 35 warnings for dynamic properties and existing code |
| `omarchy-shell shell rescanPlugins && omarchy plugin list --json` | Exit 0, Omacell appears as enabled |
| `./tests/run` | Pass: 30 Python tests, JavaScript tests, fixtures, and manifest validation |
| Portable `validate_plugin.py` | Pass |

The lint command used `/usr/lib/qt6/bin` on `PATH`.
The installed clone contains the same widget patch as the source checkout.
Live vertical appearance, popup placement, and Omarchy 4.5 runtime behavior remain untested.
These results do not establish marketplace approval.

## GPS consent fix

Date: 2026-12-07. Source: `47c4b11` plus the GPS consent changes.
This change replaces the automatic GPS behavior described under Version 1.2.0.
Startup, timer, and manual status requests no longer enable location sources.
The separate Enable modem GPS action asks for confirmation, with Cancel selected by default.
Consent applies once to the selected modem. No automatic retry or restoration follows.

| Test | Result |
| --- | --- |
| `./tests/run` | Pass: 34 Python tests and JavaScript model, service, and dialog tests |
| GPS preservation tests | Pass for existing sources, a changed modem, and GPS enabled between status reads |
| Production service handlers with inert adapters | Pass for startup refresh, repeated polling, consent, and no retry after success or failure |
| Production dialog handlers with inert adapters | Pass for default Cancel, dismissal, stale modem selection, busy state, and one-time confirmation |
| Qt 6.12.1 `qmllint` with the shell import mapping | Exit 0, zero errors, 35 warnings |
| Official and portable plugin validation | Pass |
| Portable advisory security scan | No findings; process capabilities still require manual review |
| `python3 demo/screenshot.py --confirm-gps --out /tmp/omacell-gps-confirmation.png` | Pass; the dialog text and both buttons are visible |
| Shell rescan and plugin listing | Pass; the installed plugin remains enabled |
| Service status after reload | Pass; no service error, radio off, GPS disabled |

The first service call during reload returned `Target not found.`
The subsequent call succeeded after the service loaded.
The installed plugin contains the updated runtime files.
No live GPS enable request or radio change formed part of this test.
Physical pointer and keyboard interaction with the confirmation remains untested.

### Cached service recovery

The shell retained old QML code after the rescan and plugin reload.
The earlier service status result did not establish that the new code loaded.
The old service sent `gps-enable` without a modem or confirmation payload.
The updated helper waited for input from that stale caller until its timeout.

The helper now rejects a missing modem before reading input.
A regression test keeps stdin open and proves that this command exits without waiting.
All 35 Python tests and the JavaScript tests pass. QML lint exits 0.

After `omarchy restart shell`, the service reports the new `operation` field.
The live result shows `busy: false`, an empty operation, and no error.
Mobile data remains connected, and GPS remains disabled.
The GPS confirmation opens from Enable modem GPS, not from the cellular radio switch.

### Missing modem status

NetworkManager returned `enabled:missing` after ModemManager removed the unresponsive modem.
The parser now accepts `missing` as a hardware state and reports `no-modem`.
The panel retains saved profiles and the requested radio state.
It does not mislabel a missing modem as a hardware block.

All 38 Python tests and the JavaScript tests pass.
New tests cover missing hardware, retained profiles, recovery, and malformed radio output.
Official plugin validation passes.
The installed helper reports `no-modem`, one saved profile, and no parsing error.
Device recovery remains separate from the parser fix.

After administrator authentication, restarting ModemManager rediscovered the EM120R-GL.
NetworkManager automatically reconnected the saved cellular profile. Wi-Fi remained connected.
The modem reported only its existing `3gpp-lac-ci` location source as enabled.
GPS raw and NMEA sources remained disabled.
ModemManager still logged AT port timeouts during discovery, so long-term modem stability remains unproven.

### EM120R-GL port workaround

Repeated radio changes reproduced the failure after the service restart.
Ten consecutive `wwan0at0` timeouts caused ModemManager to discard the modem.
A local udev rule now excludes that AT port from ModemManager and retains the working MBIM interface.
The rule matches only WWAN AT ports under PCI vendor `0x1eac`, device `0x1001`.

The temporary rule is `/run/udev/rules.d/78-mm-em120r-ignore-at.rules`.
The persistent copy is `/etc/udev/rules.d/78-mm-em120r-ignore-at.rules`.
This machine workaround is not part of plugin installation.
ModemManager documents the port exclusion tag in its [udev reference](https://freedesktop.org/software/ModemManager/doc/1.24.2/ModemManager/ModemManager-Common-udev-tags.html).

Three sequential off/on cycles through the installed Omacell helper passed in 16 seconds.
Each cycle waited for the modem to finish disabling before enabling it again.
Each cycle reconnected without AT timeouts or modem removal.
Wi-Fi remained connected. GPS raw and NMEA capabilities remained available but disabled.
The final Omacell status was connected, idle, and free of errors.

ModemManager cannot initialize SIM hot-swap monitoring without the excluded AT port.
Duplicate bearer-disconnect warnings remain during radio shutdown, but the cycles complete.
GPS activation, SIM hot-swap, reboot persistence, and long-term stability remain untested with this workaround.

To undo the workaround, remove both rule copies as administrator.
Reload udev rules and trigger a change event for the modem AT port.
Restart ModemManager after the udev event completes.
