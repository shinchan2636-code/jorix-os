"""The PC check-up behind Jorix Home.

gather() reads facts from this PC as an ordinary user and changes nothing.
evaluate() turns those facts into plain-language results, so it can be tested without the hardware.
A fact that could not be read is None, and its check is left out: never report a guess.
"""
import json
import re
import shutil
import subprocess
import time
from collections import namedtuple
from pathlib import Path

# level: "urgent" (act now), "do" (worth fixing), "note" (good to know), "ok"
Check = namedtuple("Check", "id level title detail label command", defaults=(None, None))

SOURCE = "https://github.com/shinchan2636-code/jorix-os/blob/main/docs"
NVIDIA_IMAGE = "ghcr.io/shinchan2636-code/jorix-os-nvidia-open:latest"
HOLD = 'status=$?; echo; read -rp "Press Enter to close..." _; exit $status'
SWITCH_NVIDIA = ('echo "This downloads the Nvidia version of Jorix OS (several GB)."; '
                 'echo "Your files and apps stay. It starts after you restart."; '
                 'read -rp "Type yes to continue: " a; [ "$a" = yes ] || exit 0; '
                 f'sudo bootc switch {NVIDIA_IMAGE}; {HOLD}')
RESTART = "busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptReboot"


def run(*cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def system_versions():
    """(an update waits for a restart, age in days of the running version)"""
    try:
        deployments = json.loads(run("rpm-ostree", "status", "--json"))["deployments"]
        booted = next(d for d in deployments if d.get("booted"))
        return any(d.get("staged") for d in deployments), int((time.time() - booted["timestamp"]) / 86400)
    except (TypeError, ValueError, KeyError, StopIteration):
        return None, None


def secure_boot():
    if not Path("/sys/firmware/efi").exists():
        return None
    try:
        return next(Path("/sys/firmware/efi/efivars").glob("SecureBoot-*")).read_bytes()[4] == 1
    except (OSError, StopIteration, IndexError):
        return None


def encrypted():
    device = (run("findmnt", "-no", "SOURCE", "/var") or "").strip().split("[")[0]
    types = run("lsblk", "-sno", "TYPE", device) if device.startswith("/dev/") else None
    return None if types is None else "crypt" in types.split()


def backup_set_up():
    text = read(Path.home() / ".var/app/org.gnome.World.PikaBackup/config/pika-backup/backup.json")
    return bool(text and '"repo"' in text)


def battery_health():
    """What the battery can still hold, as a percentage of when it was new."""
    for bat in Path("/sys/class/power_supply").glob("BAT*"):
        for kind in ("energy", "charge"):
            try:
                return round(100 * int(read(bat / f"{kind}_full")) / int(read(bat / f"{kind}_full_design")))
            except (TypeError, ValueError, ZeroDivisionError):
                pass
    return None


def nvidia_cards():
    ids = []
    for dev in Path("/sys/bus/pci/devices").glob("*"):
        if read(dev / "vendor") == "0x10de" and (read(dev / "class") or "").startswith("0x03"):
            ids.append(int(read(dev / "device"), 16))
    return ids


def failing_drives():
    """Names of drives that report their own failure. UDisks lets ordinary users read this."""
    try:
        from gi.repository import Gio
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        objects = bus.call_sync("org.freedesktop.UDisks2", "/org/freedesktop/UDisks2",
                                "org.freedesktop.DBus.ObjectManager", "GetManagedObjects",
                                None, None, Gio.DBusCallFlags.NONE, 10000).unpack()[0]
    except Exception:   # no UDisks, or it did not answer
        return None
    bad = []
    for faces in objects.values():
        drive = "org.freedesktop.UDisks2.Drive"
        if (faces.get(f"{drive}.Ata", {}).get("SmartFailing")
                or faces.get("org.freedesktop.UDisks2.NVMe.Controller", {}).get("SmartCriticalWarning")):
            bad.append(faces.get(drive, {}).get("Model") or "A drive")
    return bad


def firmware_updates():
    try:
        devices = json.loads(run("fwupdmgr", "get-updates", "--json", timeout=40))["Devices"]
        return [d["Name"] for d in devices if d.get("Releases")]
    except (TypeError, ValueError, KeyError):
        return []


def online():
    try:
        from gi.repository import Gio
        return Gio.NetworkMonitor.get_default().get_network_available()
    except ImportError:
        return None


KINDS = {"0x0280": "Wi-Fi", "0x0200": "Network port", "0x0300": "Graphics", "0x0302": "Graphics", "0x0380": "Graphics",
         "0x0401": "Sound", "0x0403": "Sound"}
# kind: (id, how to say it, what to do without it)
WORDS = {"Wi-Fi": ("wifi", "Wi-Fi", "A USB Wi-Fi adapter or a network cable works instead."),
         "Network port": ("network-port", "network port", "Wi-Fi or a USB network adapter works instead."),
         "Graphics": ("graphics", "graphics card", "The screen works, but video and games are slow."),
         "Sound": ("sound", "sound", "USB or Bluetooth headphones and speakers work instead.")}


def is_live():
    """Started from the USB stick, with nothing installed."""
    return "rd.live.image" in (read("/proc/cmdline") or "") or Path.home().name == "liveuser"


def parts():
    """(kind, name, Jorix OS has a driver for it) for the parts inside this PC that need one."""
    found = []
    for dev in sorted(Path("/sys/bus/pci/devices").glob("*")):
        kind = KINDS.get((read(dev / "class") or "")[:6])
        if kind:
            name = re.sub(r" \(rev \w+\)$", "", (run("lspci", "-s", dev.name) or "").strip()).split(": ", 1)[-1]
            found.append((kind, name or kind, (dev / "driver").exists()))
    return found


def biggest_disk():
    """Size in GB of the largest disk inside the PC, 0 if there is none, None if that could not be read."""
    try:
        disks = json.loads(run("lsblk", "-Jbdo", "NAME,SIZE,RM,TYPE,TRAN"))["blockdevices"]
    except (TypeError, ValueError, KeyError):
        return None
    return max((int(d["size"]) / 1e9 for d in disks if d["type"] == "disk" and not d["rm"] and d["tran"] != "usb"
                and not d["name"].startswith("zram")), default=0)


def windows_drive():
    from jorix_files import windows_drives   # it uses run() from this file
    drives, locked = windows_drives()
    return "locked" if locked and not drives else bool(drives)


def gather():
    staged, age = system_versions()
    disk = shutil.disk_usage("/var" if Path("/var/home").exists() else "/")
    memory = re.search(r"MemTotal:\s+(\d+)", read("/proc/meminfo") or "")
    firewall = subprocess.run(["systemctl", "is-active", "-q", "firewalld"]).returncode == 0
    live = is_live()
    return {
        "live": live, "parts": parts(), "render": any(Path("/dev/dri").glob("renderD*")),
        "wifi": any(Path("/sys/class/net").glob("*/wireless")), "uefi": Path("/sys/firmware/efi").exists(),
        "disk": biggest_disk(), "bluetooth": any(Path("/sys/class/bluetooth").glob("hci*")),
        "online": online(), "staged": staged, "age": age,
        "backup": backup_set_up(), "free": disk.free / 1e9, "total": disk.total / 1e9,
        "encrypted": encrypted(), "battery": battery_health(),
        "laptop": any(Path("/sys/class/power_supply").glob("BAT*")),
        "secure_boot": secure_boot(), "firewall": firewall,
        "nvidia": nvidia_cards(), "nvidia_driver": Path("/usr/bin/nvidia-smi").exists(),
        "failing": failing_drives(), "firmware": [] if live else firmware_updates(),
        "windows_drive": windows_drive(),
        "memory": round(int(memory[1]) / 1e6) if memory else None, "kvm": Path("/dev/kvm").exists(),
    }


def hardware(f, add):
    """Report parts Jorix OS cannot drive. True if the graphics are among them."""
    for kind, name, driver in f["parts"]:
        if not driver:
            id, word, instead = WORDS[kind]
            add("driver-" + id, "do", f"Jorix OS has no driver for the {word}", f"{name} does not work with Jorix OS. {instead}")
    cards = [driver for kind, _, driver in f["parts"] if kind == "Graphics"]
    if all(cards) and not f["render"]:
        add("graphics", "do", "The graphics run without acceleration",
            "Jorix OS has no full driver for this graphics card, so video and games are slow.")
    return not all(cards) or not f["render"]


def battery(f, add):
    if f["battery"] is not None and f["battery"] < 60:
        add("battery", "note", f"The battery holds {f['battery']}% of what it did when new",
            "It runs down much sooner than it used to. A new battery fixes that.")
    elif f["battery"] is not None:
        add("battery", "ok", f"The battery holds {f['battery']}% of what it did when new", "")


LEVELS = ["urgent", "do", "note", "ok"]


def ready(f):
    """From the USB stick: will Jorix OS work on this PC? Nothing here changes the PC."""
    out = []

    def add(*args):
        out.append(Check(*args))

    if not f["uefi"]:
        add("uefi", "urgent", "This PC starts in the old BIOS mode",
            "Jorix OS installs only on PCs that start in UEFI mode. Look for UEFI or CSM in the PC's setup screen. "
            "Very old PCs do not have it.")
    if f["disk"] == 0:
        add("disk", "urgent", "No disk was found inside this PC",
            "If it has one, look in the PC's setup screen for a storage setting called RAID or Intel RST and change "
            "it to AHCI. Windows on that disk may then not start until you change it back.")
    elif f["disk"] is not None and f["disk"] < 64:
        add("disk", "note", f"The disk in this PC is {f['disk']:.0f} GB",
            "Jorix OS is tested on 80 GB. A smaller disk leaves little room for apps and files.")
    elif f["disk"]:
        add("disk", "ok", f"A {f['disk']:.0f} GB disk to install on", "")

    slow = hardware(f, add)
    if any(i >= 0x1e00 for i in f["nvidia"]):
        add("graphics", "note", "Use the Nvidia installer for this PC",
            "Its Nvidia card gets the right driver from the Nvidia version of Jorix OS. "
            "The standard version also installs, and Jorix Home can switch it later.")
    elif f["nvidia"]:
        add("graphics", "note", "This older Nvidia card has basic support only",
            "Everyday work is fine; demanding games are not. The Nvidia version needs a GTX 16, RTX 20 or newer card.")
    elif not slow:
        add("graphics", "ok", "Jorix OS supports the graphics card", next(n for k, n, _ in f["parts"] if k == "Graphics"))
    for kind in ("Wi-Fi", "Network port", "Sound"):
        names = [n for k, n, driver in f["parts"] if k == kind and driver]
        if names or (kind == "Wi-Fi" and f["wifi"]):   # Wi-Fi on USB is not in the list of parts
            add(WORDS[kind][0], "ok", f"Jorix OS supports the {WORDS[kind][1]}", names[0] if names else "")
    if not f["wifi"] and not any(k == "Wi-Fi" for k, _, _ in f["parts"]):
        add("wifi", "note", "No Wi-Fi was found in this PC",
            "That is normal for a desktop PC on a cable. If this PC has Wi-Fi, Jorix OS has no driver for it: "
            "a USB Wi-Fi adapter works instead.")
    if f["bluetooth"]:
        add("bluetooth", "ok", "Jorix OS supports the Bluetooth", "")

    if f["memory"] is not None and f["memory"] < 8:
        add("memory", "note", f"This PC has {f['memory']} GB of memory",
            "Jorix OS is tested with 8 GB. With less it may be slow when several programs are open.")
    elif f["memory"] is not None:
        add("memory", "ok", f"{f['memory']} GB of memory", "")
    if f["secure_boot"]:
        add("secure-boot", "ok", "Secure Boot is on",
            "After installing, a blue screen appears once. The installer shows the steps for it.")
    elif f["secure_boot"] is False:
        add("secure-boot", "ok", "Secure Boot is off", "Jorix OS installs either way.")
    if f["windows_drive"] is True:
        add("windows-drive", "note", "This PC has a Windows drive",
            "Installing Jorix OS on that drive erases Windows and every file on it. Copy your files to another "
            "drive first. Afterwards Jorix Home copies them back.")
    elif f["windows_drive"] == "locked":
        add("windows-drive", "note", "This PC has a Windows drive locked with BitLocker",
            "Jorix OS cannot read it, and installing on that drive erases it. Start Windows and copy your files "
            "to another drive before you install.")
    battery(f, add)
    if f["online"] is False:
        add("online", "note", "Not connected to the internet",
            "To test the Wi-Fi, connect from the network icon on the taskbar.")
    elif f["online"]:
        add("online", "ok", "Connected to the internet", "")
    return sorted(out, key=lambda c: LEVELS.index(c.level))


def evaluate(f):
    if f["live"]:
        return ready(f)
    out = []

    def add(*args):
        out.append(Check(*args))

    if f["failing"]:
        add("drive", "urgent", f"{f['failing'][0]} is failing",
            "The drive itself reports that it may stop working. Copy your files to another drive today, "
            "then replace it.", "Back up now", "jorix-backup")
    elif f["failing"] is not None:
        add("drive", "ok", "No drive reports a fault", "")

    if f["online"] is False:
        add("online", "do", "This PC is not connected to the internet",
            "Updates and new apps need a connection.", "Open network settings", "systemsettings kcm_networkmanagement")
    elif f["online"]:
        add("online", "ok", "Connected to the internet", "")

    if f["staged"]:
        add("update", "do", "An update is ready", "Restart when it suits you. Your current version is kept, "
            "so you can go back.", "Restart", RESTART)
    elif f["age"] is not None and f["age"] > 45:
        add("update", "do", f"This version of Jorix OS is {f['age']} days old",
            "Jorix OS normally updates itself. Updating now brings the latest security fixes.",
            "Update now", "jorix-update")
    elif f["age"] is not None:
        add("update", "ok", "Jorix OS is up to date", "Updates download by themselves.")

    if f["free"] < 10 or f["free"] / f["total"] < 0.05:
        add("space", "do", f"Only {f['free']:.0f} GB of space is left",
            "Updates and apps can fail when the drive is full. This removes app parts nothing uses any more; "
            "your files are not touched.", "Free up space", "terminal:flatpak uninstall --unused; " + HOLD)
    else:
        add("space", "ok", f"{f['free']:.0f} GB of space is free", "")

    if f["backup"]:
        add("backup", "ok", "A backup is set up in Pika Backup", "Open Pika Backup to see when it last ran.")
    else:
        add("backup", "do", "Your files are not backed up",
            "If this drive fails or the PC is lost, your files go with it. You need an external drive.",
            "Set up backup", "jorix-backup")

    # Turing (GTX 16 and RTX 20) and newer cards have ids from 0x1e00 and work with the open driver.
    if hardware(f, add):
        pass
    elif any(i >= 0x1e00 for i in f["nvidia"]) and not f["nvidia_driver"]:
        add("graphics", "do", "Your Nvidia card needs the Nvidia version of Jorix OS",
            "This version has only basic support for the card, so games run slowly.",
            "Switch version", "terminal:" + SWITCH_NVIDIA)
    elif f["nvidia"] and not f["nvidia_driver"]:
        add("graphics", "note", "This older Nvidia card has basic support only",
            "The Nvidia version of Jorix OS needs a GTX 16, RTX 20 or newer card. Everyday work is fine; "
            "demanding games are not.")
    else:
        add("graphics", "ok", "The graphics driver is right for this PC", "")

    if f["firewall"]:
        add("firewall", "ok", "The firewall is on", "")
    else:
        add("firewall", "do", "The firewall is off", "Other devices on the network can reach programs on this PC.",
            "Turn on firewall", "pkexec systemctl enable --now firewalld")

    if f["firmware"]:
        add("firmware", "do", f"New firmware for {f['firmware'][0]}",
            "Firmware is the software built into the hardware. Plug a laptop in before you start.",
            "Install firmware", "terminal:fwupdmgr update; " + HOLD)

    if f["secure_boot"]:
        add("secure-boot", "ok", "Secure Boot is on", "")
    elif f["secure_boot"] is False:
        add("secure-boot", "note", "Secure Boot is off",
            "It stops tampered software from starting before Jorix OS. The guide has the steps to turn it on.",
            "Read the guide", f"xdg-open {SOURCE}/INSTALL.md")

    if f["encrypted"]:
        add("encryption", "ok", "Your drive is encrypted", "")
    elif f["encrypted"] is False and f["laptop"]:
        add("encryption", "note", "This laptop's drive is not encrypted",
            "Anyone who takes the laptop can read your files. Encryption can only be chosen when installing.",
            "Read the guide", f"xdg-open {SOURCE}/INSTALL.md")

    battery(f, add)

    if f["windows_drive"] is True:
        add("windows-drive", "note", "A Windows drive is connected",
            "Jorix OS can copy your documents, pictures and bookmarks from it. The drive is not changed.",
            "Find my files", "page:files")
    elif f["windows_drive"] == "locked":
        add("windows-drive", "note", "A Windows drive is locked with BitLocker",
            "Open it in Files with its password or recovery key. Then Jorix OS can copy your files from it.",
            "Open Files", "nohup setsid dolphin >&/dev/null")

    return sorted(out, key=lambda c: LEVELS.index(c.level))


def headline(checks, live=False):
    todo = [c for c in checks if c.level in ("urgent", "do")]
    if live:
        if any(c.level == "urgent" for c in todo):
            return "Jorix OS cannot be installed on this PC yet"
        if not todo:
            return "This PC is ready for Jorix OS"
        return "One thing needs a look before you install" if len(todo) == 1 else \
            f"{len(todo)} things need a look before you install"
    if any(c.level == "urgent" for c in todo):
        return "Act on this today"
    words = ["", "One thing needs you", "Two things need you", "Three things need you", "Four things need you"]
    if not todo:
        return "This PC is in good shape"
    return words[len(todo)] if len(todo) < len(words) else f"{len(todo)} things need you"


def full_windows(f):
    """Can this PC run a complete Windows in WinBoat? One plain sentence."""
    if not f["kvm"]:
        return "Not ready on this PC: turn on virtualisation in its setup screen (often called VT-x, AMD-V or SVM)."
    if f["memory"] is not None and f["memory"] < 7:
        return f"This PC has {f['memory']} GB of memory. Windows inside Jorix OS needs about 8 GB in total."
    if f["free"] < 40:
        return f"Free up space first: it needs 32 GB and this PC has {f['free']:.0f} GB left."
    return f"This PC is ready for it: virtualisation is on and it has {f['memory']} GB of memory."


def find_programs(text, apps):
    """Known Windows programs that match what a person typed, best match first."""
    words = re.sub(r"[^a-z0-9+ ]", "", text.lower()).strip()
    if len(words) < 2:
        return []
    joined = words.replace(" ", "")
    names = [(a, (a["name"] + " " + a.get("also", "")).lower()) for a in apps]
    return [a for a, n in sorted(names, key=lambda p: not p[1].startswith(words))
            if words in n or joined in re.sub(r"[^a-z0-9+]", "", n)]


FILLER = set("a an the my is are it does do not no wont cant isnt doesnt dont with to on in of i have working work works "
             "problem broken fix help".split())


def find_actions(text, actions):
    """Actions that answer what a person typed, such as "my wifi is not working"."""
    words = [w for w in re.sub(r"[^a-z0-9 ]", "", text.lower().replace("-", "")).split() if w not in FILLER]
    if not words or len("".join(words)) < 3:
        return []
    about = [(a, (a["title"] + " " + a["description"] + " " + a.get("also", "")).lower().replace("-", "")) for a in actions]
    return [a for a, t in sorted(about, key=lambda p: words[0] not in p[0]["title"].lower()) if all(w in t for w in words)]


def is_app(flatpak_id):
    """The store search also lists add-ons, which cannot be opened by themselves."""
    return not re.search(r"\.(plugins?|extensions?|addons?|baseapp|gtk3theme|codecs)\.", flatpak_id + ".", re.I)
