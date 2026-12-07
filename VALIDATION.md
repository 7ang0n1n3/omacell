# Local validation

Date: 2026-12-07. Target: Omarchy 4.6.0-1, Quickshell, Quectel EM120R-GL.
Implementation commit: `350b234`.

| Test | Result |
| --- | --- |
| `./tests/run` | Pass: 18 Python tests, JavaScript model tests, fictional fixtures, and manifest validation |
| Toolkit `validate_plugin.py --security cellular` | Pass with the expected process-execution review notice |
| `omarchy plugin validate cellular` | Pass |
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
| Shell log review | No Cellular QML errors. Quickshell logged its external-module-path warning. |
| Visual preview | Blocked: both displays were off |

The add and enable commands each reported an IPC timeout after they changed the configuration.
Subsequent service calls and discovery confirmed that Cellular loaded and remained enabled.

The test did not wake the displays or start another desktop shell.
Pointer behavior, popup appearance, vertical layout, and multi-monitor appearance still need visual inspection.
No screenshot or GPS satellite fix is claimed.

The tests restored the mobile connection and GPS enablement.
Saved profiles, APNs, authentication, Wi-Fi, and other widgets remained in place.
