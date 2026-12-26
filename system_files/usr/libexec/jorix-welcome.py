#!/usr/bin/python3
"""Jorix Home: checks this PC, says in plain words what needs attention, and starts the fix.

jorix-welcome.py              open the window
jorix-welcome.py --login      at login: open the first time, afterwards only warn about something urgent
jorix-welcome.py --check      print the check-up as text

The actions come from /usr/share/jorix/welcome.yml, the checks from jorix_checks.py.
"""
import json
import math
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import yaml

import jorix_checks as checks

DATA = Path(os.environ.get("JORIX_DATA", "/usr/share/jorix"))
STATE = Path.home() / ".local/state/jorix-home.json"
APP_ID = "au.com.jrcomtech.JorixWelcome"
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
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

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
button:focus-visible, entry:focus-within, expander title:focus-visible { outline: 2px solid #00D4FF; outline-offset: 2px; }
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
        self.update_property([Gtk.AccessibleProperty.LABEL], [checks.headline(results)])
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
        for name, text in [("This PC", "This PC")] + [(s["title"], s["tab"]) for s in SCREENS[1:]]:
            b = Gtk.ToggleButton(label=text, css_classes=["nav"], group=first)
            first = first or b
            b.connect("toggled", lambda b, n=name: b.get_active() and self.go(n))
            bar.pack_start(b)
            self.nav[name] = b
        self.search = Gtk.SearchEntry(placeholder_text="Can it run…? Try Photoshop", width_chars=24, max_width_chars=26)
        self.search.update_property([Gtk.AccessibleProperty.LABEL], ["Find a program"])
        self.search.connect("search-changed", self.find)
        self.search.connect("stop-search", lambda e: e.set_text(""))
        self.search.set_key_capture_widget(self)   # typing anywhere starts a search
        bar.pack_end(self.search)
        self.set_titlebar(bar)
        self.set_child(self.pages)

        self.notes = {}
        self.pages.add_named(self.home_page(), "This PC")
        for s in SCREENS[1:]:
            self.pages.add_named(self.scroll(self.actions_page(s)), s["title"])
        self.found = box(margin_start=40, margin_end=40, margin_top=28, margin_bottom=28)
        self.pages.add_named(self.scroll(self.found), "search")
        first.set_active(True)
        self.connect("notify::is-active", self.focused)
        self.check()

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
            page.append(self.action_row(a))
        return page

    def action_row(self, a):
        r = row(a["title"], a["description"],
                [options_button(a) if "options" in a else button(a.get("button", "Open"), a["id"], a["title"])])
        if a["id"] == "jorix-winboat":
            self.notes["windows"] = label("", "name")
            self.notes["windows"].set_visible(False)
            r.get_first_child().append(self.notes["windows"])
        return r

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
        self.headline.set_label(checks.headline(results))
        self.under.set_label(f"{len(results)} things checked just now. Nothing leaves this PC.")
        first = True
        for c in results:
            if c.level == "ok":
                self.fine_list.append(row(c.title, c.detail, level="ok"))
                continue
            buttons = [button(c.label, c.command, c.title, main=first and c.level != "note")] if c.label else []
            first = False
            r = row(c.title, c.detail, buttons, c.level)
            r.get_first_child().set_tooltip_text(LEVEL_NAME[c.level])
            self.todo.append(r)
        self.fine.set_label(f"{len(fine)} checks are fine")
        self.fine.set_visible(bool(fine))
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
        words = text.lower().split()
        actions = [a for a in ACTIONS.values()
                   if len(text) > 2 and all(w in (a["title"] + " " + a["description"]).lower() for w in words)]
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
        GLib.timeout_add(350, self.search_store, text, store, skip)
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

    def search_store(self, text, store, skip):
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
                store.append(row(name, about, [button("Install", f"jorix-open-windows --install {app}", name)], "ok"))
            if not found and not skip:
                store.append(row("Not found in the store", "Check the spelling, or try the Windows installer below."))
        threading.Thread(target=work, daemon=True).start()
        return False


def main():
    app = Gtk.Application(application_id=APP_ID)

    def activate(_):
        window = app.get_active_window()
        if not window:
            css = Gtk.CssProvider()
            css.load_from_data(CSS, -1)
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 700)
            window = Home(app)
            save_state(opened=True)
        window.present()
    app.connect("activate", activate)
    return app.run([])


if __name__ == "__main__":
    sys.exit(main())
