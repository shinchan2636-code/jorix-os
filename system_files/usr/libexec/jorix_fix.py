"""Something not working? Find the cause, fix it when that is safe, and say what was found.

Each function returns (fixed or fine, what to tell the person, a command that opens the right settings or None).
"""
import re
import shlex
import socket
import time
from datetime import datetime
from pathlib import Path

import jorix_checks as checks

SINK = "@DEFAULT_AUDIO_SINK@"


def run(*cmd, timeout=20):
    return checks.run("env", "LC_ALL=C", *cmd, timeout=timeout)   # read the answers in one language


def sound():
    settings = "systemsettings kcm_pulseaudio"

    def look():
        level = re.search(r"Volume: ([\d.]+)( \[MUTED\])?", run("wpctl", "get-volume", SINK) or "")
        about = run("wpctl", "inspect", SINK) or ""
        name = re.search(r'node\.description = "(.*)"', about)
        return (None if not level or "auto_null" in about else (float(level[1]), bool(level[2]))), name[1] if name else "the speakers"
    now, name = look()
    if now and (now[1] or now[0] < 0.05):
        run("wpctl", "set-mute", SINK, "0")
        run("wpctl", "set-volume", SINK, "0.5")
        now, name = look()
        if now and not now[1] and now[0] >= 0.05:
            return True, f"The sound was off. It is on now, at {now[0]:.0%}, through {name}.", settings
    run("systemctl", "--user", "restart", "wireplumber", "pipewire", "pipewire-pulse")
    time.sleep(3)
    now, name = look()
    if not now:
        return False, "No speakers or headphones were found. Plug them in again, then press the button once more.", settings
    return True, (f"The sound system was restarted. Sound goes to {name} at {now[0]:.0%}. "
                  "If that is the wrong place, choose another one in the sound settings."), settings


def internet():
    settings = "systemsettings kcm_networkmanagement"

    def look():
        devices = [d.split(":") for d in (run("nmcli", "-t", "-f", "TYPE,STATE", "device") or "").splitlines()]
        return ([s for t, s in devices if t in ("wifi", "ethernet")],
                (run("nmcli", "networking", "connectivity", "check") or "").strip())
    devices, state = look()
    if not devices:
        return False, ("This PC has no working network adapter, or Jorix OS has no driver for it. "
                       "A network cable or a USB adapter gets you online. Then make a support report."), settings
    turned_on = False
    if (run("nmcli", "radio", "wifi") or "").strip() == "disabled":
        run("nmcli", "radio", "wifi", "on")
        turned_on = True
        time.sleep(8)
        devices, state = look()
    if state == "full":
        return True, ("Wi-Fi was turned off. It is on now and the internet works." if turned_on else
                      "The internet works. If one website does not open, the fault is with that website."), None
    if state == "portal":
        return False, "This network wants you to sign in first, as hotels and airports do.", \
            "xdg-open http://fedoraproject.org/static/hotspot.txt"
    if not any(s.startswith("connected") for s in devices):
        return False, ("Wi-Fi was turned off and is on now. " if turned_on else "") + \
            "This PC is not connected to a network. Choose your Wi-Fi, or plug in a cable.", settings
    router = re.search(r"default via (\S+)", run("ip", "route") or "")
    if router and run("ping", "-c1", "-W3", router[1]) is not None:
        return False, ("This PC reaches your router, but the router has no internet. "
                       "Restart the router. If that does not help, call your internet provider."), None
    run("nmcli", "networking", "off")
    run("nmcli", "networking", "on")
    time.sleep(10)
    if look()[1] == "full":
        return True, "The connection was stuck. It was restarted and the internet works.", None
    return False, "This PC is connected but gets no answer from the router. Restart the router, then try again.", settings


def bluetooth():
    settings = "systemsettings kcm_bluetooth"
    if not any(Path("/sys/class/bluetooth").glob("hci*")):
        return False, "No Bluetooth was found in this PC. A small USB Bluetooth adapter adds it.", None

    def on():
        return "Powered: yes" in (run("bluetoothctl", "show") or "")
    if on():
        return True, ("Bluetooth is on. Put the device in pairing mode, usually by holding its button "
                      "until a light blinks, then add it in the settings."), settings
    run("rfkill", "unblock", "bluetooth")
    run("bluetoothctl", "power", "on")
    time.sleep(2)
    if not on():
        run("pkexec", "systemctl", "restart", "bluetooth", timeout=120)
        time.sleep(3)
        run("bluetoothctl", "power", "on")
        time.sleep(2)
    if on():
        return True, "Bluetooth was off. It is on now.", settings
    return False, "Bluetooth does not turn on. Restart the PC. If that does not help, make a support report.", settings


def printing():
    settings = "systemsettings kcm_printer_manager"
    printers = re.findall(r"^printer (\S+) (.*)$", run("lpstat", "-p") or "", re.M)
    if not printers:
        return False, ("No printer is set up. Turn the printer on, connect it to the same network or by USB, "
                       "then add it in the settings."), settings
    waiting = len((run("lpstat", "-o") or "").splitlines())
    paused = [name for name, state in printers if state.startswith("disabled")]
    if paused:
        for name in paused:
            run("pkexec", "cupsenable", name, timeout=120)
        still = re.findall(r"^printer (\S+) disabled", run("lpstat", "-p") or "", re.M)
        if still:
            return False, f"{still[0]} is paused and could not be started. Check its paper, ink and cable.", settings
        return True, f"{paused[0]} was paused. It is running again" + \
            (f" and prints the {waiting} waiting now." if waiting else "."), settings
    if waiting:
        return False, (f"{waiting} waiting to print. The printer does not take them: "
                       "check that it is on and has paper."), settings
    return True, f"{printers[0][0]} is ready and nothing is waiting. Print a test page from the settings.", settings


def desktop():
    ok = run("systemctl", "--user", "restart", "plasma-plasmashell") is not None
    return ok, ("The taskbar and desktop were restarted. Your open programs are not affected." if ok else
                "The taskbar could not be restarted. Log out and in again."), None


def clean(text):
    """Take names and addresses out of a report before a person shares it."""
    text = re.sub(r"\b[0-9a-fA-F]{2}(:[0-9a-fA-F]{2}){5}\b", "[hardware address]", text)
    text = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[address]", text)
    text = re.sub(r"\b[0-9a-fA-F]{1,4}(?::[0-9a-fA-F]{0,4}){3,7}\b", "[address]", text)
    text = re.sub(r"\S+@\S+\.\w+", "[email]", text)
    for word, instead in ((Path.home().name, "[user]"), (socket.gethostname(), "[this-pc]")):
        if len(word) > 2:
            text = re.sub(rf"\b{re.escape(word)}\b", instead, text)
    return text


def report():
    parts = [("Check-up", "\n".join(f"{c.level:6} {c.title}" for c in checks.evaluate(checks.gather())))]
    for title, cmd in (("Version", ("rpm-ostree", "status")), ("Kernel", ("uname", "-r")),
                       ("Processor", ("lscpu",)), ("Devices", ("lspci", "-k")), ("USB", ("lsusb",)),
                       ("Memory", ("free", "-h")), ("Drives", ("lsblk", "-o", "NAME,SIZE,TYPE,FSTYPE,MODEL")),
                       ("Services that failed", ("systemctl", "--failed", "--no-legend")),
                       ("Errors since the PC started", ("journalctl", "-b", "-p", "err", "-n", "150", "--no-hostname", "-q"))):
        parts.append((title, run(*cmd, timeout=40) or "(nothing to show)"))
    folder = Path((run("xdg-user-dir", "DOCUMENTS") or "").strip() or Path.home())
    file = folder / f"Jorix OS report {datetime.now():%Y-%m-%d %H%M}.txt"
    folder.mkdir(parents=True, exist_ok=True)
    file.write_text(clean("\n\n".join(f"== {t} ==\n{b.strip()}" for t, b in parts)) + "\n")
    if checks.is_live():
        return True, (f"Saved in Documents as {file.name}. This PC runs from the USB stick, so copy the file to another "
                      "drive or send it before you turn the PC off. User name, PC name, email and network addresses "
                      "were taken out."), f"xdg-open {shlex.quote(str(file))}"
    return True, (f"Saved in Documents as {file.name}. It stays on this PC until you send it. "
                  "User name, PC name, email and network addresses were taken out. Read it before you share it."), \
        f"xdg-open {shlex.quote(str(file))}"


FIXES = {"sound": sound, "internet": internet, "bluetooth": bluetooth, "printing": printing,
         "desktop": desktop, "report": report}
