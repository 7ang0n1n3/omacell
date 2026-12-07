# Cellular

The plugin controls mobile data from a panel beside the Network widget.

- ID: `io.github.7ang0n1n3.cellular`.
- Entry points: `BarWidget.qml` and `Service.qml`.
- Each widget owns its panel and keyboard selection.
- One service owns polling, command serialization, and status for all monitors.
- NetworkManager owns saved connections, authentication, and the radio state.
- Dependencies: Omarchy, Python 3, NetworkManager, ModemManager, and iproute2.
- The helper uses fixed argument arrays. It never reads passwords or changes APNs.
- No remote endpoints, automatic repairs, privileged helpers, or GPS coordinate collection.
- IPC exposes status, refresh, radioOn, radioOff, connectProfile, and disconnectProfile.
- Missing tools, missing modems, locked SIMs, radio blocks, and command failures remain distinct.
- Tests cover command boundaries, parser failures, state changes, and markup in display text.
- Removal stops polling. Saved connections and the current radio state remain in NetworkManager.
- GPS control, profile editing, SIM switching, hotspots, and traffic history remain outside this version.
