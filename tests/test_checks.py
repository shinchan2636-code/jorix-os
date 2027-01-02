"""What Jorix Home says about different PCs. Run: python3 tests/test_checks.py"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "system_files/usr/libexec"))
import jorix_checks as c

GOOD = dict(online=True, staged=False, age=3, backup=True, free=500, total=1000, encrypted=True, battery=None,
            laptop=False, secure_boot=True, firewall=True, nvidia=[], nvidia_driver=False, failing=[],
            firmware=[], memory=16, kvm=True, windows_drive=False, live=False, render=True, wifi=True, uefi=True,
            disk=500, bluetooth=True, parts=[("Graphics", "Intel UHD", True), ("Sound", "HD Audio", True),
                                             ("Network port", "Realtek", True), ("Wi-Fi", "Intel AX200", True)])
UNKNOWN = GOOD | dict(online=None, staged=None, age=None, encrypted=None, secure_boot=None, failing=None, memory=None)


def level(id, **facts):
    return next((r.level for r in c.evaluate(GOOD | facts) if r.id == id), None)


assert all(r.level == "ok" for r in c.evaluate(GOOD)) and c.headline(c.evaluate(GOOD)) == "This PC is in good shape"
ids = {r.id for r in c.evaluate(UNKNOWN)}
assert not ids & {"online", "update", "encryption", "secure-boot", "drive"}, "never report what could not be read"

for want, id, facts in [
    ("urgent", "drive", dict(failing=["Disk A"])),
    ("do", "update", dict(staged=True)), ("do", "update", dict(age=60)), ("ok", "update", dict(age=45)),
    ("do", "space", dict(free=8)), ("do", "space", dict(free=30, total=1000)), ("ok", "space", dict(free=30, total=120)),
    ("do", "backup", dict(backup=False)), ("do", "firewall", dict(firewall=False)),
    ("do", "graphics", dict(nvidia=[0x2684])),                       # RTX 4090 on the standard version
    ("do", "graphics", dict(nvidia=[0x2184])),                       # GTX 1660
    ("note", "graphics", dict(nvidia=[0x1b80])),                     # GTX 1080: the Nvidia version cannot help
    ("ok", "graphics", dict(nvidia=[0x2684], nvidia_driver=True)),
    ("note", "encryption", dict(encrypted=False, laptop=True)), (None, "encryption", dict(encrypted=False)),
    ("note", "battery", dict(battery=48)), ("note", "secure-boot", dict(secure_boot=False)),
]:
    assert level(id, **facts) == want, (id, facts, level(id, **facts))

r = c.evaluate(GOOD | dict(failing=["Disk A"], backup=False))
assert r[0].id == "drive" and c.headline(r) == "Act on this today"
assert c.headline(c.evaluate(GOOD | dict(backup=False))) == "One thing needs you"
assert "virtualisation" in c.full_windows(GOOD | dict(kvm=False)) and "ready" in c.full_windows(GOOD)

# a part without a driver is reported on the installed PC and from the USB stick
assert level("driver-wifi", parts=[("Wi-Fi", "Broadcom", False), ("Graphics", "Intel", True)]) == "do"
assert level("graphics", render=False) == "do" and level("graphics", parts=[("Graphics", "X", False)]) is None
LIVE = GOOD | dict(live=True)
usb = lambda **facts: c.evaluate(LIVE | facts)
assert all(r.level == "ok" for r in usb()) and c.headline(usb(), True) == "This PC is ready for Jorix OS"
assert not {r.id for r in usb()} & {"backup", "update", "firewall", "space", "encryption"}, "nothing is installed yet"
assert c.headline(usb(uefi=False), True) == c.headline(usb(disk=0), True) == "Jorix OS cannot be installed on this PC yet"
assert c.headline(usb(parts=[("Sound", "X", False), ("Graphics", "Y", True)]), True) == "One thing needs a look before you install"
assert c.headline(usb(render=False, parts=[("Wi-Fi", "X", False), ("Graphics", "Y", True)]), True).startswith("2 things")
for id, want, facts in [("disk", "note", dict(disk=32)), ("graphics", "note", dict(nvidia=[0x2684])),
                        ("graphics", "note", dict(nvidia=[0x1b80])), ("windows-drive", "note", dict(windows_drive=True)),
                        ("windows-drive", "note", dict(windows_drive="locked")), ("memory", "note", dict(memory=4)),
                        ("wifi", "note", dict(wifi=False, parts=[("Graphics", "Y", True)])),
                        ("wifi", "ok", dict(parts=[("Graphics", "Y", True)])),   # Wi-Fi on USB
                        ("disk", None, dict(disk=None)), ("battery", "note", dict(battery=40))]:
    got = next((r.level for r in usb(**facts) if r.id == id), None)
    assert got == want, (id, facts, got)
assert not any(r.command for r in usb(uefi=False, disk=0, windows_drive=True, nvidia=[0x2684])), "nothing to run from the stick"

apps = json.loads((ROOT / "system_files/usr/share/jorix/windows-apps.json").read_text())
for typed, want in {"photoshop": "Photoshop", "Excel": "Microsoft 365", "vs code": "Visual Studio Code", "visualstudio": "Visual Studio Code",
                    "VALORANT": "Valorant", "edge": "Microsoft Edge", "x": None, "qqq": None}.items():
    got = c.find_programs(typed, apps)
    assert (got[0]["name"] if got else None) == want, (typed, got[:1])
actions = (ROOT / "system_files/usr/share/jorix/welcome.yml").read_text()
for r in c.evaluate(GOOD | dict(failing=["A"], age=60, backup=False)):
    assert not (r.command or "").startswith("jorix-") or f'id: "{r.command}"' in actions, r
assert c.is_app("org.videolan.VLC") and not c.is_app("org.videolan.VLC.Plugin.bdj")
assert c.is_app("com.example.Pluginator")
print("ok")
