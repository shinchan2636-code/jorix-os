"""Copying from Windows must never lose or overwrite a file, and the fixer must name the right cause.
Run: python3 tests/test_files_and_fix.py"""
import json, os, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "system_files/usr/libexec"))
import jorix_checks as checks, jorix_files as files, jorix_fix as fix

with tempfile.TemporaryDirectory() as tmp:
    drive, home = Path(tmp, "WINDRIVE"), Path(tmp, "home")
    raul = drive / "Users/Raul"
    def put(path, text, when=1_700_000_000):
        path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text); os.utime(path, (when, when))
    put(raul / "Documents/letter.txt", "from windows")
    put(raul / "Documents/work/plan.txt", "plan")
    put(raul / "Documents/desktop.ini", "junk")
    put(raul / "OneDrive - Work/Documents/cloud.txt", "cloud")
    put(raul / "Pictures/a.jpg", "jpg")
    (raul / "Documents/letter.txt").chmod(0o777)
    put(Path(tmp, "elsewhere/Documents/secret.txt"), "secret")
    (raul / "OneDrive - Trap").symlink_to(Path(tmp, "elsewhere"))
    put(drive / "Users/Public/Documents/x.txt", "public")
    (raul / "Documents/My Music").symlink_to(raul / "Pictures")
    put(raul / "AppData/Local/Google/Chrome/User Data/Default/Bookmarks", json.dumps({"roots": {"bookmark_bar": {
        "name": "Bar", "children": [{"type": "url", "name": "A <b>", "url": "https://a.au/?x=1&y=2"}]}}}))
    put(home / "Documents/letter.txt", "mine, do not touch")
    people = files.people_on(drive)
    assert [p.name for p in people] == ["Raul"]
    docs = people[0].folders[0]
    assert (docs.name, docs.files) == ("Documents", 3), docs
    to = lambda n: home / n
    before = sorted((str(p), p.stat().st_mtime) for p in drive.rglob("*"))
    assert files.bring(people[0], ["Documents"], target=to) == (3, 0, [])
    assert (home / "Documents/letter.txt").read_text() == "mine, do not touch"
    assert (home / "Documents/letter (from Windows).txt").read_text() == "from windows"
    assert (home / "Documents/letter (from Windows).txt").stat().st_mode & 0o777 == 0o644, "never runnable"
    assert (home / "Documents/cloud.txt").exists() and not (home / "Pictures").exists()
    assert "https://a.au/?x=1&amp;y=2" in (home / "Documents/Bookmarks from Chrome.html").read_text()
    assert files.bring(people[0], ["Documents"], target=to) == (0, 3, []), "a second run copies nothing"
    assert before == sorted((str(p), p.stat().st_mtime) for p in drive.rglob("*")), "the Windows drive is unchanged"
    assert files.bring(people[0], ["Pictures"], target=to, stopped=lambda: True)[0] == 0
    real, files.shutil.copy2 = files.shutil.copy2, lambda a, b: Path(b).write_text("ha")   # a cut-off copy
    copied, _, failed = files.bring(people[0], ["Pictures"], target=to)
    assert copied == 0 and len(failed) == 1 and not list((home / "Pictures").iterdir()), "no half files"
    files.shutil.copy2 = real
    assert files.homes(drive) and not files.homes(Path(tmp, "home/Documents")), "only offer to copy what is there"
    ext = Path(tmp, "USB"); put(ext / "Documents/b.txt", "b")
    assert files.people_on(ext)[0].name == "USB"

fix.time.sleep = lambda s: None
def pc(answers):
    """A pretend PC: the first matching command answers; a list gives its answers in turn."""
    def run(*cmd, timeout=0):
        line = " ".join(cmd[2:])
        for start, answer in answers.items():
            if line.startswith(start):
                return (answer.pop(0) if len(answer) > 1 else answer[0]) if isinstance(answer, list) else answer
        return None
    fix.checks.run = run

pc({"wpctl get-volume": ["Volume: 0.40 [MUTED]", "Volume: 0.50"], "wpctl inspect": 'node.description = "Speakers"'})
assert fix.sound()[:2] == (True, "The sound was off. It is on now, at 50%, through Speakers.")
pc({"wpctl get-volume": "Volume: 1.00", "wpctl inspect": 'node.name = "auto_null"'})
assert not fix.sound()[0]
for answers, good, words in [
    ({"nmcli -t": "loopback:connected"}, False, "no working network adapter"),
    ({"nmcli -t": "wifi:connected", "nmcli networking conn": "full"}, True, "The internet works"),
    ({"nmcli -t": "wifi:unavailable", "nmcli radio wifi on": "", "nmcli radio": "disabled", "nmcli networking conn": ["none", "full"]}, True, "was turned off"),
    ({"nmcli -t": "wifi:disconnected", "nmcli networking conn": "none"}, False, "not connected to a network"),
    ({"nmcli -t": "wifi:connected", "nmcli networking conn": "portal"}, False, "sign in"),
    ({"nmcli -t": "wifi:connected", "nmcli networking conn": "limited", "ip route": "default via 10.0.0.1 dev w", "ping": ""}, False, "router has no internet"),
    ({"nmcli -t": "wifi:connected", "nmcli networking conn": ["limited", "full"], "ip route": "default via 10.0.0.1 dev w"}, True, "was stuck"),
]:
    pc(answers); r = fix.internet(); assert r[0] == good and words in r[1], (answers, r)
pc({"lpstat -p": ["printer HP disabled since", "printer HP is idle."], "lpstat -o": "HP-1 raul"})
assert fix.printing()[0]
pc({}); assert "No printer" in fix.printing()[1]
fix.socket.gethostname = lambda: "raul-pc"
dirty = "raul-pc 192.168.1.20 aa:bb:cc:dd:ee:ff fe80::1ff:fe23:4567:890a raul@jrcomtech.com.au at 12:30:45"
assert fix.clean(dirty).endswith("at 12:30:45") and not any(w in fix.clean(dirty) for w in ("192.", "aa:bb", "fe80", "raul"))

import yaml
actions = [a for s in yaml.safe_load((ROOT / "system_files/usr/share/jorix/welcome.yml").read_text())["screens"] for a in s["actions"]]
assert all(a["fix"] in fix.FIXES for a in actions if "fix" in a)
for typed, want in {"no sound": "jorix-fix-sound", "my wifi is not working": "jorix-fix-internet", "Wi-Fi": "jorix-fix-internet",
                    "printer": "jorix-fix-printing", "bluetooth": "jorix-fix-bluetooth", "frozen": "jorix-frozen", "phone": "jorix-phone"}.items():
    got = checks.find_actions(typed, actions); assert got and got[0]["id"] == want, (typed, [a["id"] for a in got])
assert checks.find_actions("not working", actions) == []
print("ok")
