# Omacell screens

These screenshots show Omacell 1.3.0 with fictional connection details.
The capture tool does not change live connections.

## Main panel

![Main panel](main.png)

## Add connection

![Add connection](add-connection.png)

## Edit connection

![Edit connection](edit-connection.png)

## Wi-Fi hotspot

![Wi-Fi hotspot](hotspot.png)

## GPS confirmation

![Enable GPS confirmation](gps-enable.png)

![Disable GPS confirmation](gps-disable.png)

## Delete connection

![Delete connection confirmation](delete-connection.png)

## Capture

From the repository root, run these commands with an unlocked desktop:

```bash
python3 demo/screenshot.py --out docs/screenshots/main.png
python3 demo/screenshot.py --editor profile --out docs/screenshots/add-connection.png
python3 demo/screenshot.py --editor profile --edit-existing --out docs/screenshots/edit-connection.png
python3 demo/screenshot.py --editor hotspot --out docs/screenshots/hotspot.png
python3 demo/screenshot.py --confirm-delete --out docs/screenshots/delete-connection.png
python3 demo/screenshot.py --confirm-gps --out docs/screenshots/gps-enable.png
python3 demo/screenshot.py --confirm-gps --disable-gps --out docs/screenshots/gps-disable.png
```
