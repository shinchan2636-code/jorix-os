"""Bring a person's files over from a Windows drive.

The Windows drive is opened read-only. Nothing on this PC is overwritten: a different file with the
same name is kept, and the one from Windows is saved next to it. Running it again copies only what is missing.
"""
import html
import json
import os
import shutil
from collections import namedtuple
from pathlib import Path

import jorix_checks as checks
from jorix_checks import run

FOLDERS = {"Desktop": "DESKTOP", "Documents": "DOCUMENTS", "Pictures": "PICTURES", "Music": "MUSIC",
           "Videos": "VIDEOS", "Downloads": "DOWNLOAD"}
BROWSERS = {"Chrome": "AppData/Local/Google/Chrome/User Data", "Edge": "AppData/Local/Microsoft/Edge/User Data",
            "Brave": "AppData/Local/BraveSoftware/Brave-Browser/User Data"}
NOT_PEOPLE = {"public", "default", "default user", "all users", "defaultapppool", "wdagutilityaccount"}
JUNK = {"desktop.ini", "thumbs.db"}

Folder = namedtuple("Folder", "name paths files bytes")
Person = namedtuple("Person", "name drive folders bookmarks")


def windows_drives():
    """(drives that may hold Windows files, True if one is locked with BitLocker). Opens nothing."""
    try:
        devices = json.loads(run("lsblk", "-Jbo", "PATH,FSTYPE,SIZE,MOUNTPOINTS"))["blockdevices"]
    except (TypeError, ValueError, KeyError):
        return [], False
    drives, locked = [], False
    while devices:
        d = devices.pop()
        devices += d.get("children", [])
        where = next((m for m in d.get("mountpoints") or [] if m), None)
        if d["fstype"] == "BitLocker":
            locked = locked or not d.get("children")   # an unlocked one has its opened drive as a child
        elif d["fstype"] in ("ntfs", "exfat") and (where or int(d["size"]) > 5e9):   # smaller ones are recovery partitions
            drives.append((d["path"], where))
    return drives, locked


def open_drive(device, where):
    if where:
        return Path(where)
    run("udisksctl", "mount", "-b", device, "-o", "ro", timeout=120)   # may ask for the password
    found = (run("findmnt", "-no", "TARGET", device) or "").splitlines()
    return Path(found[0]) if found else None


def files_in(folder):
    """Every real file. Windows' links to other folders are skipped, so nothing is copied twice."""
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d)) and d != "$RECYCLE.BIN"]
        for n in names:
            p = Path(root, n)
            if n.lower() not in JUNK and not p.is_symlink():
                yield p


def size(path):
    try:
        return path.stat().st_size
    except OSError:
        return 0


def person_in(home, name, drive):
    folders = []
    onedrives = [d for d in home.glob("OneDrive*") if d.is_dir() and not d.is_symlink()]   # Windows often moves the folders there
    for f in FOLDERS:
        paths = [p / f for p in [home, *onedrives] if (p / f).is_dir() and not (p / f).is_symlink()]
        sizes = [size(p) for path in paths for p in files_in(path)]
        if sizes:
            folders.append(Folder(f, paths, len(sizes), sum(sizes)))
    marks = {}
    for browser, where in BROWSERS.items():
        for file in sorted((home / where).glob("*/Bookmarks")):
            marks[browser if browser not in marks else f"{browser} {file.parent.name}"] = file
    return Person(name, drive, folders, marks) if folders or marks else None


def homes(root):
    """(folder, name) of each person on a Windows drive, or of an external drive someone copied their folders to."""
    users = root / "Users"
    if users.is_dir():
        return [(h, h.name) for h in sorted(users.iterdir())
                if h.is_dir() and not h.is_symlink() and h.name.lower() not in NOT_PEOPLE]
    return [(root, root.name or "This drive")] if any((root / f).is_dir() for f in FOLDERS) else []


def people_on(root):
    found = []
    for home, name in homes(root):
        try:
            if p := person_in(home, name, root.name):
                found.append(p)
        except OSError:
            pass   # a folder Windows does not let us read
    return found


def target_folder(name):
    where = (run("xdg-user-dir", FOLDERS[name]) or "").strip()
    return Path(where) if where and Path(where) != Path.home() else Path.home() / name


def same(a, b):
    """The same file as far as size and time say. Windows card formats keep time to 2 seconds."""
    x, y = a.stat(), b.stat()
    return x.st_size == y.st_size and abs(x.st_mtime - y.st_mtime) <= 2


def copy_file(source, target):
    """True if copied, False if it was already here."""
    number = 1
    first = target
    while target.exists() or target.is_symlink():
        if target.is_file() and same(source, target):
            return False
        extra = " (from Windows)" if number == 1 else f" (from Windows {number})"
        target = first.with_name(first.stem + extra + first.suffix)
        number += 1
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(f".jorix-part-{os.getpid()}")
    try:
        shutil.copy2(source, part)
        part.chmod(0o644)   # Windows drives show every file as a program anyone may change
        if part.stat().st_size != source.stat().st_size:
            raise OSError("the copy is not complete")
        part.rename(target)
    finally:
        part.unlink(missing_ok=True)
    return True


def bookmarks_page(text):
    """Chrome's bookmarks as the web page every browser can import."""
    out = ["<!DOCTYPE NETSCAPE-Bookmark-file-1>", '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
           "<TITLE>Bookmarks</TITLE>", "<H1>Bookmarks</H1>", "<DL><p>"]

    def add(node):
        if node.get("type") == "url":
            out.append(f'<DT><A HREF="{html.escape(node["url"])}">{html.escape(node.get("name", ""))}</A>')
        elif node.get("children"):
            out.extend([f"<DT><H3>{html.escape(node.get('name', ''))}</H3>", "<DL><p>"])
            for child in node["children"]:
                add(child)
            out.append("</DL><p>")
    for root in json.loads(text)["roots"].values():
        if isinstance(root, dict):
            add(root)
    return "\n".join(out + ["</DL><p>"])


def bring(person, names, progress=lambda done, total: None, stopped=lambda: False, target=target_folder):
    """Copy the chosen folders and the bookmarks. Returns copied, already here, [(file, why it failed)]."""
    copied, here, failed, done = 0, 0, [], 0
    chosen = [f for f in person.folders if f.name in names]
    total = sum(f.bytes for f in chosen)
    for folder in chosen:
        for path in folder.paths:
            for source in files_in(path):
                if stopped():
                    return copied, here, failed
                done += size(source)
                try:
                    if copy_file(source, target(folder.name) / source.relative_to(path)):
                        copied += 1
                    else:
                        here += 1
                except OSError as e:
                    if e.errno == 28:   # this PC is full: every other file would fail too
                        raise
                    failed.append((str(source), e.strerror or str(e)))
                progress(done, total)
    for browser, file in person.bookmarks.items():
        page = target("Documents") / f"Bookmarks from {browser}.html"
        try:
            if not page.exists():
                text = bookmarks_page(file.read_text(encoding="utf-8"))
                page.parent.mkdir(parents=True, exist_ok=True)
                page.write_text(text, encoding="utf-8")
        except (OSError, ValueError, KeyError, AttributeError) as e:
            failed.append((str(file), str(e)))
    return copied, here, failed


def amount(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{max(1, round(n / 1e6))} MB"
