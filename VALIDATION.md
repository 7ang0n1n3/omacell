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
