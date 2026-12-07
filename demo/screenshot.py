#!/usr/bin/env python3
"""Capture fictional UI through Omarchy's supported plugin preview tool."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--editor", choices=("profile", "hotspot"))
    parser.add_argument("--edit-existing", action="store_true")
    parser.add_argument("--confirm-delete", action="store_true")
    parser.add_argument("--confirm-gps", action="store_true")
    parser.add_argument("--disable-gps", action="store_true")
    parser.add_argument("--cancel-editor", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "preview.png")
    args = parser.parse_args()
    if args.edit_existing and args.editor != "profile":
        parser.error("--edit-existing requires --editor profile")
    if args.confirm_delete and args.editor:
        parser.error("--confirm-delete cannot be combined with --editor")
    if args.disable_gps and not args.confirm_gps:
        parser.error("--disable-gps requires --confirm-gps")
    if args.confirm_gps and (args.editor or args.confirm_delete):
        parser.error("--confirm-gps cannot be combined with another dialog")
    if args.cancel_editor and not args.editor:
        parser.error("--cancel-editor requires --editor")
    monitors = json.loads(subprocess.check_output(["hyprctl", "monitors", "-j"]))
    if not monitors or not any(m["dpmsStatus"] for m in monitors):
        raise RuntimeError("Turn on a display before the preview.")
    sessions = subprocess.check_output(["loginctl", "list-sessions", "--no-legend"], text=True).splitlines()
    desktop = [row.split()[0] for row in sessions if "seat0" in row.split()]
    if len(desktop) != 1 or subprocess.check_output(["loginctl", "show-session", desktop[0], "-p", "LockedHint", "--value"], text=True).strip() != "no":
        raise RuntimeError("Unlock the desktop before the preview.")
    with tempfile.TemporaryDirectory(prefix="omacell-preview-", dir=os.environ.get("XDG_RUNTIME_DIR")) as work:
        folder = Path(work) / "plugin"
        shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(".git", "__pycache__", "preview.png"))
        fixture = json.loads((ROOT / "demo/fixtures/example.json").read_text())
        widget = folder / "BarWidget.qml"
        text = widget.read_text().replace('property string previewJson: ""',
            'property string previewJson: ' + json.dumps(json.dumps(fixture)))
        if args.editor:
            text = text.replace('property string editorMode: ""', 'property string editorMode: ' + json.dumps(args.editor))
        if args.edit_existing:
            profile = {"uuid": fixture["profiles"][0]["uuid"], "name": "Demo SIM", "apn": "demo.example",
                       "username": "", "auth": "chap", "metered": "yes", "autoconnect": True}
            text = text.replace('property var editorProfile: ({})', 'property var editorProfile: (' + json.dumps(profile) + ')')
        if args.confirm_delete:
            text = text.replace('property var deleteProfile: null',
                                'property var deleteProfile: (' + json.dumps(fixture["profiles"][0]) + ')')
        if args.confirm_gps:
            text = text.replace('property string gpsModem: ""',
                                'property string gpsModem: "/org/freedesktop/ModemManager1/Modem/0"')
            if args.disable_gps:
                text = text.replace('property string gpsAction: ""', 'property string gpsAction: "disable"')
        output = Path(work) / "panel.png"
        timer = """
    property bool previewCaptured: false
    Timer {
        interval: 200
        repeat: true
        running: !root.previewCaptured
        onTriggered: {
            if (!root.opened) { root.open(); return; }
            if (popup.morph < 0.999 || popup.drawnHeight < 100) return;
            if (CANCEL_EDITOR && root.editorMode !== "") {
                editor.item.canceled();
                return;
            }
            root.previewCaptured = true;
            // The parent frame supplies the actual popup background and border.
            keys.parent.parent.grabToImage(function(result) {
                result.saveToFile(OUTPUT_PATH);
                root.close();
            });
        }
    }
""".replace("OUTPUT_PATH", json.dumps(str(output))).replace("CANCEL_EDITOR", "true" if args.cancel_editor else "false")
        end = text.rfind("}")
        widget.write_text(text[:end] + timer + text[end:])
        subprocess.run(["omarchy", "agent", "look", "plugin", str(folder), "--out", str(Path(work) / "bar.png")], check=True, timeout=40)
        if not output.is_file():
            raise RuntimeError("The popup preview did not render.")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output, args.out)
        print("Captured fictional UI:", args.out)


if __name__ == "__main__":
    main()
