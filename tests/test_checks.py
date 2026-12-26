"""What Jorix Home says about different PCs. Run: python3 tests/test_checks.py"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "system_files/usr/libexec"))
import jorix_checks as c

GOOD = dict(online=True, staged=False, age=3, backup=True, free=500, total=1000, encrypted=True, battery=None,
            laptop=False, secure_boot=True, firewall=True, nvidia=[], nvidia_driver=False, failing=[],
            firmware=[], memory=16, kvm=True, windows_drive=False)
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
