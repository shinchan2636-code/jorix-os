"""Checks for jorix-open-windows. Run: python3 tests/test_windows_helper.py [--online]"""
import importlib.machinery, importlib.util, json, re, sys, tempfile, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
loader = importlib.machinery.SourceFileLoader("helper", str(ROOT / "system_files/usr/bin/jorix-open-windows"))
h = importlib.util.module_from_spec(importlib.util.spec_from_loader("helper", loader)); loader.exec_module(h)
h.KNOWN = ROOT / "system_files/usr/share/jorix/windows-apps.json"

for f, want in {"vlc-3.0.21-win64.exe": "VLC", "ZoomInstallerFull.exe": "Zoom", "OfficeSetup.exe": "Microsoft 365",
                "ChromeSetup.exe": "Google Chrome", "SteamSetup.exe": "Steam", "OBS-Studio-31.0-Windows-Installer.exe": "OBS Studio",
                "VSCodeUserSetup-x64-1.99.exe": "Visual Studio Code", "7z2409-x64.exe": None, "jobs-report.exe": None,
                "MyPayrollTool.msi": None}.items():
    got = h.known_app(f); assert (got and got["name"]) == want, (f, got)

with tempfile.TemporaryDirectory() as t:
    h.PREFIX, h.MENU = Path(t) / "p", Path(t) / "m"
    d = h.PREFIX / "drive_c/ProgramData/Microsoft/Windows/Start Menu/Programs/7-Zip"; d.mkdir(parents=True)
    for n in ("7-Zip File Manager.lnk", "7-Zip Help.lnk", "Uninstall.lnk"): (d / n).touch()
    assert [p.stem for p in h.shortcuts()] == ["7-Zip File Manager"]
    h.add_to_menu(d / "7-Zip File Manager.lnk")
    text = (h.MENU / "jorix-windows-7-zip-file-manager.desktop").read_text()
    assert f'--run "{d}/7-Zip File Manager.lnk"' in text, text
    log = Path(t) / "windows.log"
    log.write_text("FileNotFoundError: Environment variable not set or is empty: PROTONPATH\n"); assert h.no_proton(log)
    log.write_text("wine: Unhandled page fault\n"); assert not h.no_proton(log)
assert h.desktop_quote('a"$b%') == '"a\\\\"\\\\$b%%"'

if "--online" in sys.argv:
    bad = []
    for a in json.loads(h.KNOWN.read_text()):
        if "flatpak" in a:
            try: urllib.request.urlopen("https://flathub.org/api/v2/appstream/" + a["flatpak"], timeout=30)
            except Exception as e: bad.append((a["flatpak"], str(e)))
    assert not bad, bad
    print("all Flathub IDs exist")
print("ok")
