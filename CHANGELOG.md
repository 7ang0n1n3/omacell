# Changelog

## 1.3.0 - 2026-12-07

Status polling no longer enables modem GPS automatically.
Add separate GPS enable and disable actions with explicit confirmation.
Disable only GPS raw and NMEA sources and preserve other location sources.
Refresh modem status after each GPS action so the button shows the current action.
Remove automatic GPS retries and restoration.
Handle NetworkManager's missing radio state without losing saved profiles from the panel.

## 1.2.0 - 2026-12-07

Enable supported GPS modes automatically when mobile data connects.
Restore GPS after reconnection while Omacell runs. Retry failures once a minute.
The plugin does not read coordinates or require a satellite fix.

## 1.1.1 - 2026-12-07

Fix empty space after canceling a connection or hotspot form.

## 1.1.0 - 2026-12-07

- Add, edit, and delete mobile profiles from the panel.
- Set APN, authentication, credentials, metering, and automatic connection.
- Start and stop a protected Wi-Fi hotspot.
- Ask before profile deletion or Wi-Fi sharing starts.
- Send new passwords through standard input and D-Bus.

This release requires python-gobject and libnm.

## 1.0.0 - 2026-12-07

The initial release uses the name Omacell and plugin ID `io.github.7ang0n1n3.omacell`.

The first release adds cellular controls and modem details to the Omarchy bar.

- Turn the cellular radio on or off.
- Connect or disconnect saved GSM profiles.
- View carrier, signal, network type, APN, IP, and DNS information.
- View metering, interface traffic totals, modem model, SIM slot, and GPS enablement.
- Use keyboard navigation and native Omarchy controls.
- Share one status reader across monitors.

The tested environment is Omarchy 4.6.0-1 with a Quectel EM120R-GL modem.
The radio and connection controls passed live tests.
The preview uses fictional data.

Turning the radio off also disables GPS on the tested modem.
Omacell reports GPS enablement but does not restore it or request coordinates.

Other modem models and Omarchy versions require testing.
The plugin does not provide hotspot control, APN editing, SIM unlocking, or billing totals.
