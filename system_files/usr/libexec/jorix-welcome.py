#!/usr/bin/python3
"""Jorix Home: checks this PC, says in plain words what needs attention, and starts the fix.

jorix-welcome.py              open the window
jorix-welcome.py --login      at login: open the first time, afterwards only warn about something urgent
jorix-welcome.py --check      print the check-up as text
jorix-welcome.py --page NAME  open on a page: "files" or the name of a tab

The actions come from /usr/share/jorix/welcome.yml, the checks from jorix_checks.py.
"""
import json
import math
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import yaml

import jorix_checks as checks
import jorix_files as files
import jorix_fix as fix

DATA = Path(os.environ.get("JORIX_DATA", "/usr/share/jorix"))
STATE = Path.home() / ".local/state/jorix-home.json"
APP_ID = "au.com.jrcomtech.JorixWelcome"
LIVE = checks.is_live()   # started from the USB stick: show whether this PC is ready, and little else
ACTIONS = {a["id"]: a for s in yaml.safe_load((DATA / "welcome.yml").read_text())["screens"] for a in s["actions"]}
SCREENS = yaml.safe_load((DATA / "welcome.yml").read_text())["screens"]
PROGRAMS = json.loads((DATA / "windows-apps.json").read_text())


def start(command):
    """Run an action. It gets a terminal when it asks questions or shows progress."""
    if command in ACTIONS:
        command = ACTIONS[command]["script"]
        terminal = not command.startswith(("nohup ", "xdg-open ", "jorix-"))
    else:
        terminal = command.startswith("terminal:")
        command = command.removeprefix("terminal:")
    subprocess.Popen((["xdg-terminal-exec"] if terminal else []) + ["bash", "-c", command], start_new_session=True)


def load_state():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(**new):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(load_state() | new))


def login():
    """True when the window should open."""
    state = load_state()
    if not state.get("opened"):
        return True
    time.sleep(90)   # let the desktop settle first
    urgent = [c for c in checks.evaluate(checks.gather()) if c.level == "urgent" or c.id == "space" and c.level == "do"]
    ids = [c.id for c in urgent]
    for c in urgent:
        if c.id not in state.get("warned", []) or c.level == "urgent":
            subprocess.run(["notify-send", "-a", "Jorix Home", "-i", APP_ID, "-u", "critical", c.title, c.detail])
    save_state(warned=ids)
    return False


if "--check" in sys.argv:
    for c in checks.evaluate(checks.gather()):
        print(f"{c.level:6} {c.id:12} {c.title}")
    sys.exit()
if "--login" in sys.argv and not login():
    sys.exit()

import gi  # noqa: E402
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

COLOUR = {"urgent": (0.95, 0.30, 0.28), "do": (1.0, 0.757, 0.027), "note": (0.953, 0.965, 0.984), "ok": (0.0, 0.831, 1.0)}
LEVEL_NAME = {"urgent": "Urgent", "do": "Needs you", "note": "Good to know", "ok": "Fine"}
CSS = """
window { background: #081638; color: #F3F6FB; font-family: "Red Hat Display", "Noto Sans", sans-serif; font-size: 15px; }
headerbar { background: #0B1F4D; border: none; box-shadow: none; min-height: 52px; padding: 0 10px; color: #F3F6FB; }
headerbar windowcontrols button { color: #F3F6FB; }
headerbar button.nav { background: none; border: none; box-shadow: none; border-radius: 0; padding: 14px 12px 11px;
  color: #B9C7E6; font-weight: 600; border-bottom: 3px solid transparent; }
headerbar button.nav:hover { color: #FFFFFF; }
headerbar button.nav:checked { color: #FFFFFF; border-bottom-color: #00D4FF; }
entry { background: #132C66; color: #F3F6FB; border: 1px solid #3A59A6; border-radius: 6px; box-shadow: none; min-height: 34px; }
entry placeholder, entry image { color: #C9D4EE; opacity: 1; }
.hero { background: linear-gradient(#0B1F4D, #081638); }
.headline { font-size: 38px; font-weight: 800; letter-spacing: -0.5px; }
.page-title { font-size: 28px; font-weight: 800; }
.section { font-size: 18px; font-weight: 700; }
.quiet { color: #B9C7E6; }
.name { font-weight: 700; font-size: 16px; }
.row { padding: 14px 0; border-bottom: 1px solid #1B346F; }
button.act { background: #1B346F; color: #FFFFFF; border: none; box-shadow: none; border-radius: 6px; padding: 8px 16px; font-weight: 700; }
button.act:hover { background: #27468F; }
button.act.main { background: #0067DD; }
button.act.main:hover { background: #0077FF; }
button.act:disabled { opacity: 0.4; }
button:focus-visible, entry:focus-within, expander title:focus-visible { outline: 2px solid #00D4FF; outline-offset: 2px; }
checkbutton { padding: 8px 0; border-spacing: 10px; }
checkbutton check { background: #132C66; border: 1px solid #6F8BCB; color: #FFFFFF; min-width: 18px; min-height: 18px; }
checkbutton:checked check { background: #0067DD; border-color: #0067DD; }
progressbar trough { background: #1B346F; border: none; min-height: 8px; border-radius: 4px; }
progressbar progress { background: linear-gradient(to right, #0077FF, #00D4FF); border: none; min-height: 8px; border-radius: 4px; }
expander title { padding: 10px 0; font-weight: 600; }
popover contents { background: #132C66; color: #F3F6FB; border: 1px solid #3A59A6; border-radius: 6px; padding: 6px; }
popover button { background: none; border: none; box-shadow: none; color: #F3F6FB; padding: 8px 12px; }
popover button:hover { background: #27468F; }
scrolledwindow undershoot, scrolledwindow overshoot { background: none; }
"""


def label(text, *classes, wrap=True):
    w = Gtk.Label(label=text, xalign=0, wrap=wrap, wrap_mode=Pango.WrapMode.WORD_CHAR, css_classes=list(classes))
    if wrap:
        w.set_max_width_chars(78)
        w.set_natural_wrap_mode(Gtk.NaturalWrapMode.WORD)
    return w


def box(vertical=True, spacing=0, **kw):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=spacing, **kw)


def clear(widget):
    while child := widget.get_first_child():
        widget.remove(child)


def dot(level):
    area = Gtk.DrawingArea(content_width=14, content_height=14, valign=Gtk.Align.START, margin_top=5)

    def draw(_, cr, w, h):
        cr.set_source_rgb(*COLOUR[level])
        cr.arc(w / 2, h / 2, 5, 0, 2 * math.pi)
        if level == "note":   # a ring, so the levels differ by more than colour
            cr.set_line_width(2)
            cr.stroke()
        else:
            cr.fill()
    area.set_draw_func(draw)
    return area


def row(title, detail, buttons=(), level=None):
    r = box(False, 14, css_classes=["row"])
    if level:
        r.append(dot(level))
    text = box(spacing=2, hexpand=True)
    text.append(label(title, "name"))
    if detail:
        text.append(label(detail, "quiet"))
    r.append(text)
    for b in buttons:
        b.set_valign(Gtk.Align.CENTER)
        r.append(b)
    return r


def button(text, command, about, main=False):
    b = Gtk.Button(label=text, css_classes=["act", "main"] if main else ["act"])
    b.update_property([Gtk.AccessibleProperty.DESCRIPTION], [about])
    b.connect("clicked", lambda _: start(command) if isinstance(command, str) else command())
    return b


def options_button(action):
    pop = Gtk.Popover()
    items = box()
    for o in action["options"]:
        b = Gtk.Button(label=o["label"], child=label(o["label"], wrap=False))
        b.connect("clicked", lambda _, s=o["script"]: (pop.popdown(), start("terminal:" + s)))
        items.append(b)
    pop.set_child(items)
    return Gtk.MenuButton(label="Choose", popover=pop, css_classes=["options"])


class Wave(Gtk.DrawingArea):
    """The light wave from the Jorix brand. Every check is a light on it."""

    def __init__(self):
        super().__init__(content_height=140, hexpand=True)
        self.results, self.pulse, self.timer = [], None, None
        self.set_draw_func(self.draw)

    def checking(self):
        self.results = []
        if self.get_settings().get_property("gtk-enable-animations") and not self.timer:
            begin = GLib.get_monotonic_time()

            def tick(*_):
                self.pulse = ((GLib.get_monotonic_time() - begin) / 1.6e6) % 1
                self.queue_draw()
                return True
            self.timer = self.add_tick_callback(tick)

    def show(self, results):
        if self.timer:
            self.remove_tick_callback(self.timer)
        self.timer = self.pulse = None
        # what needs you sits on the crest at the right, where the wave turns gold
        self.results = list(reversed(results))
        self.update_property([Gtk.AccessibleProperty.LABEL], [checks.headline(results, LIVE)])
        self.queue_draw()

    @staticmethod
    def y(x, h, shift=0.0, size=1.0):
        return h * (0.52 + size * 0.30 * math.cos(1.5 * math.pi * (x - 0.2 + shift)))   # low on the left, crest on the right

    def line(self, cr, w, h, shift, size):
        for i in range(0, 101):
            cr.line_to(w * i / 100, self.y(i / 100, h, shift, size))

    def draw(self, _, cr, w, h):
        import cairo
        needs = [r for r in self.results if r.level in ("urgent", "do")]
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        self.line(cr, w, h, 0.12, 0.6)   # the quieter second line
        cr.set_source_rgba(0, 0.467, 1, 0.55)
        cr.set_line_width(1.5)
        cr.stroke()
        light = cairo.LinearGradient(0, 0, w, 0)
        light.add_color_stop_rgb(0, 0, 0.467, 1)
        light.add_color_stop_rgb(0.45, *COLOUR["ok"])
        start_warm = 1 - (len(needs) + 0.5) / max(len(self.results), 1) if needs else 1
        light.add_color_stop_rgb(max(0.46, start_warm - 0.08), *COLOUR["ok"])
        light.add_color_stop_rgb(1, *(COLOUR["do"] if needs else COLOUR["ok"]))
        for width, alpha in ((16, 0.07), (9, 0.12), (2.5, 1)):
            self.line(cr, w, h, 0, 1)
            cr.set_line_width(width)
            cr.push_group()
            cr.set_source(light)
            cr.stroke()
            cr.pop_group_to_source()
            cr.paint_with_alpha(alpha)
        for i, r in enumerate(self.results):
            x = (i + 0.5) / len(self.results)
            self.light(cr, w * x, self.y(x, h), COLOUR[r.level], r.level in ("urgent", "do"))
        if self.pulse is not None:
            self.light(cr, w * self.pulse, self.y(self.pulse, h), (1, 1, 1), True)

    @staticmethod
    def light(cr, x, y, colour, strong):
        import cairo
        size = 26 if strong else 12
        glow = cairo.RadialGradient(x, y, 0, x, y, size)
        glow.add_color_stop_rgba(0, *colour, 0.75)
        glow.add_color_stop_rgba(1, *colour, 0)
        cr.set_source(glow)
        cr.arc(x, y, size, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.arc(x, y, 5.5 if strong else 3.2, 0, 2 * math.pi)
        cr.fill()


class Home(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Jorix Home", default_width=960, default_height=700,
                         icon_name=APP_ID)
        self.facts, self.busy, self.checked = None, False, 0
        self.pages = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120)
        bar = Gtk.HeaderBar(title_widget=Gtk.Label())
        self.nav, first = {}, None
        tabs = [s for s in SCREENS[1:] if not LIVE or s["tab"] == "Fix"]   # apps are not on the USB stick
        for name, text in [("This PC", "This PC")] + [(s["title"], s["tab"]) for s in tabs]:
            b = Gtk.ToggleButton(label=text, css_classes=["nav"], group=first)
            first = first or b
            b.connect("toggled", lambda b, n=name: b.get_active() and self.go(n))
            b.connect("clicked", lambda _, n=name: self.go(n))   # also back from the files page
            bar.pack_start(b)
            self.nav[name] = b
        self.search = Gtk.SearchEntry(placeholder_text="Can it run…? Try Photoshop", width_chars=24, max_width_chars=26)
        self.search.update_property([Gtk.AccessibleProperty.LABEL], ["Find a program"])
        self.search.connect("search-changed", self.find)
        self.search.connect("stop-search", lambda e: e.set_text(""))
        self.search.set_visible(not LIVE)
        if not LIVE:
            self.search.set_key_capture_widget(self)   # typing anywhere starts a search
        bar.pack_end(self.search)
        self.set_titlebar(bar)
        self.set_child(self.pages)

        self.notes = {}
        self.pages.add_named(self.home_page(), "This PC")
        for s in tabs:
            self.pages.add_named(self.scroll(self.actions_page(s)), s["title"])
        self.files_page = box(margin_start=40, margin_end=40, margin_top=28, margin_bottom=28)
        self.pages.add_named(self.scroll(self.files_page), "files")
        self.copying = None
        self.connect("close-request", lambda _: self.copying and self.copying.set())
        self.found = box(margin_start=40, margin_end=40, margin_top=28, margin_bottom=28)
        self.pages.add_named(self.scroll(self.found), "search")
        first.set_active(True)
        self.connect("notify::is-active", self.focused)
        self.check()

    def open_page(self, name):
        if name == "files":
            self.pages.set_visible_child_name("files")
            if not self.copying:
                self.look_for_files()
        else:
            next(b for b in self.nav.values() if b.get_label().lower() == name.lower()).set_active(True)

    def do(self, command):
        """A command from the check-up: a page of this window, or something to start."""
        return (lambda: self.open_page(command[5:])) if command.startswith("page:") else command

    def go(self, name):
        if self.search.get_text():
            self.search.set_text("")
        self.pages.set_visible_child_name(name)

    @staticmethod
    def scroll(child):
        return Gtk.ScrolledWindow(child=child, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)

    def home_page(self):
        page = box()
        hero = box(css_classes=["hero"])
        words = box(spacing=4, margin_start=40, margin_end=40, margin_top=30)
        self.headline = label("Checking this PC", "headline")
        self.under = label("This takes a few seconds.", "quiet")
        words.append(self.headline)
        words.append(self.under)
        hero.append(words)
        self.wave = Wave()
        hero.append(self.wave)
        page.append(hero)
        body = box(margin_start=40, margin_end=40, margin_bottom=28)
        self.todo = box()
        self.fine = Gtk.Expander(visible=False, margin_top=6)
        self.fine_list = box()
        self.fine.set_child(self.fine_list)
        body.append(self.todo)
        if LIVE:   # the install button stays in view, above the list of what works
            self.install = button("Install", "liveinst", "Install Jorix OS", main=True)
            body.append(row("Install Jorix OS on this PC", "Erases the disk you choose, with everything on it. "
                            "Copy your files to another drive first.", [self.install]))
            body.append(self.fine)
            page.append(body)
            return self.scroll(page)
        body.append(self.fine)
        body.append(label("Get started", "section", wrap=False))
        body.get_last_child().set_margin_top(22)
        for a in SCREENS[0]["actions"]:
            if a["id"] != "jorix-backup":   # the check-up above covers it
                body.append(self.action_row(a))
        page.append(body)
        return self.scroll(page)

    def actions_page(self, screen):
        page = box(margin_start=40, margin_end=40, margin_top=28, margin_bottom=28)
        page.append(label(screen["title"], "page-title"))
        page.append(label(screen["description"], "quiet"))
        page.get_last_child().set_margin_bottom(10)
        for a in screen["actions"]:
            if not (LIVE and a["id"] == "jorix-go-back"):   # nothing is installed yet
                page.append(self.action_row(a))
        if "footer" in screen:
            page.append(label(screen["footer"], "quiet"))
            page.get_last_child().set_margin_top(22)
        return page

    def action_row(self, a):
        if "fix" in a:
            return self.fix_row(a)
        if "page" in a:
            return row(a["title"], a["description"], [button(a["button"], self.do("page:" + a["page"]), a["title"])])
        r = row(a["title"], a["description"],
                [options_button(a) if "options" in a else button(a.get("button", "Open"), a["id"], a["title"])])
        if a["id"] == "jorix-winboat":
            self.notes["windows"] = label("", "name")
            self.notes["windows"].set_visible(False)
            r.get_first_child().append(self.notes["windows"])
        return r

    # --- something not working ---
    def fix_row(self, a):
        answer = box(False, 10, visible=False, margin_top=6)

        def pressed():
            b.set_sensitive(False)
            clear(answer)
            answer.append(label("Looking for the cause…", "quiet"))
            answer.set_visible(True)
            threading.Thread(target=work, daemon=True).start()

        def work():
            try:
                result = fix.FIXES[a["fix"]]()
            except Exception as e:
                print("fix failed:", a["fix"], repr(e), file=sys.stderr)
                result = False, "The check did not finish. Restart the PC, then try again.", None
            GLib.idle_add(show, *result)

        def show(good, text, command):
            clear(answer)
            answer.append(dot("ok" if good else "do"))
            answer.append(label(text, "name"))
            answer.get_last_child().set_hexpand(True)
            if command:
                answer.append(button("Open report" if a["fix"] == "report" else "Sign in" if "http" in command
                                     else "Open settings", command, a["title"]))
                answer.get_last_child().set_valign(Gtk.Align.START)
            b.set_sensitive(True)
            self.checked = 0   # look again at the PC when the person returns to the first page
        b = button(a["button"], pressed, a["title"])
        r = row(a["title"], a["description"], [b])
        r.get_first_child().append(answer)
        return r

    # --- files from Windows ---
    def files_say(self, title, text, *widgets):
        clear(self.files_page)
        self.files_page.append(label(title, "page-title"))
        self.files_page.append(label(text, "quiet"))
        self.files_page.get_last_child().set_margin_bottom(14)
        for w in widgets:
            self.files_page.append(w)

    def look_for_files(self):
        self.files_say("Looking for your files", "This can take a minute. If Jorix OS asks for your password, it is to "
                       "open the Windows drive. The drive is opened for reading only.")

        def work():
            drives, locked = files.windows_drives()
            found = []
            for device, where in drives:
                try:
                    root = files.open_drive(device, where)
                    found += files.people_on(root) if root else []
                except OSError as e:
                    print("cannot read", device, e, file=sys.stderr)
            GLib.idle_add(self.show_people, found, locked)
        threading.Thread(target=work, daemon=True).start()

    def show_people(self, people, locked):
        again = button("Look again", self.look_for_files, "Look for Windows drives again")
        again.set_halign(Gtk.Align.START)
        note = ("One drive is locked with BitLocker. Open it in Files with its password or recovery key, then look again."
                if locked else "")
        if not people:
            again.add_css_class("main")
            self.files_say("No Windows files found", note or "Connect the drive from your Windows PC, or an external drive "
                           "you copied your folders to. Then look again.", again)
            return
        self.files_say("Bring your files from Windows", "Choose what to copy. The Windows drive is not changed, and nothing "
                       "on this PC is overwritten. " + note)
        for p in people:
            self.files_page.append(label(p.name, "section"))
            checks_of = {}
            for f in p.folders:
                c = Gtk.CheckButton(label=f"{f.name}: {f.files:,} {'file' if f.files == 1 else 'files'}, {files.amount(f.bytes)}",
                                    active=f.name != "Downloads")   # mostly old installers
                checks_of[f.name] = c
                self.files_page.append(c)
            if p.bookmarks:
                self.files_page.append(label("Bookmarks from " + " and ".join(p.bookmarks) + " are included. Saved passwords "
                                             "stay locked to Windows, so export those from the browser there.", "quiet"))
            room = label("", "name")
            b = button("", lambda p=p, c=checks_of: self.copy_files(p, [n for n, x in c.items() if x.get_active()]),
                       f"Copy the files of {p.name}", main=True)
            b.set_halign(Gtk.Align.START)
            b.set_margin_top(12)
            b.set_margin_bottom(22)

            def count(*_, p=p, checks_of=checks_of, room=room, b=b):
                need = sum(f.bytes for f in p.folders if checks_of[f.name].get_active())
                free = shutil.disk_usage(Path.home()).free
                fits = need + 5e9 < free
                room.set_label("" if fits else f"Not enough space: this needs {files.amount(need)} and "
                               f"{files.amount(free)} is free. Choose less.")
                room.set_visible(not fits)
                b.set_label(f"Copy {files.amount(need)}" if need else "Copy bookmarks")
                b.set_sensitive(fits and bool(need or p.bookmarks))
            for c in checks_of.values():
                c.connect("toggled", count)
            count()
            self.files_page.append(room)
            self.files_page.append(b)
        self.files_page.append(again)

    def copy_files(self, person, names):
        self.copying = stop = threading.Event()
        bar = Gtk.ProgressBar()
        bar.update_property([Gtk.AccessibleProperty.LABEL], ["Copying your files"])
        amount = label("Starting", "name")
        amount.set_margin_top(10)
        cancel = button("Stop copying", stop.set, "Stop copying")
        cancel.set_halign(Gtk.Align.START)
        cancel.set_margin_top(18)
        self.files_say("Copying your files", "You can keep using the PC. Leave this window open and the drive connected.",
                       bar, amount, cancel)
        app = self.get_application()
        awake = app.inhibit(self, Gtk.ApplicationInhibitFlags.SUSPEND | Gtk.ApplicationInhibitFlags.LOGOUT, "Copying files")
        shown = [0.0]

        def progress(done, total):
            if time.monotonic() - shown[0] > 0.2:
                shown[0] = time.monotonic()
                GLib.idle_add(lambda: (bar.set_fraction(done / total if total else 1),
                                       amount.set_label(f"{files.amount(done)} of {files.amount(total)}")) and False)

        def work():
            try:
                result = files.bring(person, names, progress, stop.is_set)
            except OSError as e:
                result = e
            GLib.idle_add(done, result)

        def done(result):
            app.uninhibit(awake)
            self.copying = None
            back = button("Look for more files", self.look_for_files, "Look for more files")
            see = button("Open my files", 'nohup setsid xdg-open "$HOME" >&/dev/null', "Open my files", main=True)
            for b in (see, back):
                b.set_halign(Gtk.Align.START)
                b.set_margin_top(12)
            if isinstance(result, OSError):
                self.files_say("Copying stopped", f"This PC could not save more files: {result.strerror}. "
                               "What was copied is complete. Free up space, then copy again to get the rest.", back)
                return
            copied, here, failed = result
            text = f"{copied:,} files copied."
            if here:
                text += f" {here:,} were already here."
            if stop.is_set():
                self.files_say("Copying stopped", text + " Copy again to get the rest.", back)
                return
            if person.bookmarks:
                text += " Your bookmarks are in Documents: import that file in your browser."
            widgets = []
            if failed:
                text += f" {len(failed):,} could not be read. OneDrive files that were only online are the usual reason."
                box_ = Gtk.Expander(label="Files that were not copied")
                box_.set_child(label("\n".join(f"{f}: {why}" for f, why in failed[:200]), "quiet"))
                widgets.append(box_)
            self.files_say("Your files are here" if not failed else "Most of your files are here", text, *widgets, see, back)
        threading.Thread(target=work, daemon=True).start()

    # --- the check-up ---
    def focused(self, *_):
        """Look again when the person comes back from fixing something."""
        if self.is_active() and time.monotonic() - self.checked > 20:
            self.check()

    def check(self):
        if self.busy:
            return
        self.busy = True
        if self.facts is None:
            self.wave.checking()

        def work():
            try:
                facts = checks.gather()
                results = checks.evaluate(facts)
            except Exception as e:   # one unreadable PC must not leave the window saying "Checking"
                print("check-up failed:", repr(e), file=sys.stderr)
                facts, results = None, []
            GLib.idle_add(self.show_results, facts, results)
        threading.Thread(target=work, daemon=True).start()

    def show_results(self, facts, results):
        self.busy, self.checked, self.facts = False, time.monotonic(), facts
        clear(self.todo)
        clear(self.fine_list)
        self.wave.show(results)
        if facts is None:
            self.headline.set_label("The check-up did not finish")
            self.under.set_label("Everything below still works. Reopen Jorix Home to try again.")
            return
        fine = [c for c in results if c.level == "ok"]
        self.headline.set_label(checks.headline(results, LIVE))
        self.under.set_label("Checked from the USB stick. Nothing on this PC has changed." if LIVE else
                             f"{len(results)} things checked just now. Nothing leaves this PC.")
        first = True
        for c in results:
            if c.level == "ok":
                self.fine_list.append(row(c.title, c.detail, level="ok"))
                continue
            buttons = [button(c.label, self.do(c.command), c.title, main=first and c.level != "note")] if c.label else []
            first = False
            r = row(c.title, c.detail, buttons, c.level)
            r.get_first_child().set_tooltip_text(LEVEL_NAME[c.level])
            self.todo.append(r)
        self.fine.set_label(f"{len(fine)} checks are fine")
        self.fine.set_visible(bool(fine))
        if LIVE:   # the list of supported parts is the proof, so show it
            self.fine.set_expanded(not any(c.level in ("urgent", "do") for c in results))
            self.install.set_sensitive(not any(c.level == "urgent" for c in results))
        if "windows" in self.notes:
            self.notes["windows"].set_label(checks.full_windows(facts))
            self.notes["windows"].set_visible(True)

    # --- can it run? ---
    def find(self, entry):
        text = entry.get_text().strip()
        if not text:
            if self.pages.get_visible_child_name() == "search":
                self.pages.set_visible_child_name(next(n for n, b in self.nav.items() if b.get_active()))
            return
        self.pages.set_visible_child_name("search")
        clear(self.found)
        known = checks.find_programs(text, PROGRAMS)
        actions = checks.find_actions(text, ACTIONS.values())
        self.found.append(label(f"Results for {text}", "page-title"))
        for a in known[:5]:
            self.found.append(self.program_row(a))
        for a in actions[:3]:
            self.found.append(self.action_row(a) if a["id"] != "jorix-winboat" else row(
                a["title"], a["description"], [button("Open", a["id"], a["title"])]))
        store = box()
        self.found.append(store)
        waiting = label("Looking in the store…", "quiet")
        waiting.set_margin_top(14)
        store.append(waiting)
        skip = {a.get("flatpak") for a in known}
        GLib.timeout_add(350, self.search_store, text, store, skip, bool(known or actions))
        self.found.append(row("Have the Windows installer already?",
                              "Choose the .exe or .msi file. Jorix OS tries to run it, or suggests a better way.",
                              [button("Choose file", "jorix-open-windows", "Open a Windows program")]))

    def program_row(self, a):
        if "cant" in a:
            return row(a["name"], a["cant"], level="urgent")
        if "installed" in a:
            return row(a["name"], "Already part of Jorix OS.",
                       [button("Open", f"nohup setsid {a['installed']} >&/dev/null", a["name"], True)], "ok")
        if "web" in a:
            return row(a["name"], "Works in the browser. The Windows program itself does not run directly on Linux.",
                       [button("Open website", f"xdg-open {a['web']}", a["name"], True)], "note")
        return row(a["name"], "Has a Linux version. Jorix OS installs it for you.",
                   [button("Install", f"jorix-open-windows --install {a['flatpak']}", a["name"], True)], "ok")

    def search_store(self, text, store, skip, answered):
        if self.search.get_text().strip() != text:
            return False   # still typing

        def work():
            out = checks.run("flatpak", "search", "--columns=name,description,application", "--", text, timeout=25)
            lines = [line.split("\t") for line in (out or "").splitlines()]
            GLib.idle_add(done, [p for p in lines if len(p) == 3 and p[2] not in skip and checks.is_app(p[2])][:5])

        def done(found):
            if self.search.get_text().strip() != text:
                return
            clear(store)
            for name, about, app in found:
                store.append(row(name, about, [button("Install", f"jorix-open-windows --install {shlex.quote(app)}", name)], "ok"))
            if not found and not answered:
                store.append(row("Not found in the store", "Check the spelling, or try the Windows installer below."))
        threading.Thread(target=work, daemon=True).start()
        return False


def main():
    app = Gtk.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)

    def opened(_, line):   # also when a second start hands its options to the window that is already open
        args = line.get_arguments()
        window = app.get_active_window()
        if not window:
            css = Gtk.CssProvider()
            css.load_from_data(CSS, -1)
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 700)
            window = Home(app)
            save_state(opened=True)
        if "--page" in args[:-1]:
            window.open_page(args[args.index("--page") + 1])
        window.present()
        return 0
    app.connect("command-line", opened)
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
