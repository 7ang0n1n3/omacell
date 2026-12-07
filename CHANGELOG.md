# Changelog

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
