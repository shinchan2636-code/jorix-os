"""Rename Bazzite's own texts to Jorix OS: terminal greeting, ujust messages, store notes.

Only texts change, never command or file names. Links to Bazzite's support go to ours, so
their volunteers do not get our users. Notes that suggest switching to another system go.
Left alone: real product names (Bazzite Buddy, Bazzite Updater) and "Bazzite's ..." (its
drivers and signing key really are Bazzite's).
"""
import glob, re, sys
import yaml

root = sys.argv[1] if len(sys.argv) > 1 else ""
image = sys.argv[2] if len(sys.argv) > 2 else "jorix-os"
share = f"{root}/usr/share/ublue-os"
HELP = "https://github.com/shinchan2636-code/jorix-os/issues"


def reword(t):
    t = t.replace("Bazzite Portal", "Jorix OS Tools").replace("--app-name=Bazzite ", "--app-name='Jorix OS' ")
    t = re.sub(r"https://(?:discord|issues)\.bazzite\.gg/?|https://github\.com/ublue-os/bazzite/issues(?!/)", HELP, t)
    return re.sub(r"\bBazzite\b(?!'s|[ .]Buddy| Updater)", "Jorix OS", t)


def edit(path, change):
    old = open(path).read()
    new = change(old)
    assert new != old, f"nothing to change in {path}: Bazzite changed it, check build_files/reword.py"
    open(path, "w").write(new)


for f in glob.glob(f"{share}/just/*.just"):
    t = open(f).read()
    open(f, "w").write(reword(t))
for f in glob.glob(f"{share}/motd/tips/**/*.md", recursive=True):
    t = open(f).read()
    open(f, "w").write(reword(t))
for f in ("template.md", "template.sv.md"):
    # keep one help link; drop Bazzite's chat and social media
    edit(f"{share}/motd/{f}", lambda t: reword(re.sub(r"(?m)^.*(?:discord|bluesky)\.bazzite\.gg.*\n?", "", t)))
edit(f"{share}/motd/env.sh", lambda t: re.sub(
    r'(?m)^export MOTD_IMAGE_NAME=.*$', f'export MOTD_IMAGE_NAME="ghcr.io/shinchan2636-code/{image}"',
    re.sub(r'(?m)^export MOTD_IMAGE_BRANCH=.*$', 'export MOTD_IMAGE_BRANCH="latest"', t)))
for f in ("bazzite-rollback-helper", "custom-resolution-helper"):
    edit(f"{root}/usr/bin/{f}", lambda t: t.replace("https://discord.bazzite.gg", HELP))


def notes(node):
    """Reword every text; drop paragraphs that suggest moving to Bazzite DX."""
    if isinstance(node, dict):
        return {k: notes(v) for k, v in node.items()}
    if isinstance(node, list):
        return [notes(v) for v in node]
    if isinstance(node, str) and "Bazzite" in node:
        keep = [p for p in re.split(r"\n\s*\n", node) if "Bazzite DX" not in p]
        return reword("\n\n".join(keep)).strip() + "\n"
    return node


for f in glob.glob(f"{share}/bazaar/*.yaml"):
    t = open(f).read()
    if "Bazzite" in t:
        new = yaml.safe_dump(notes(yaml.safe_load(t)), sort_keys=False, allow_unicode=True, width=10000)
        assert "Bazzite DX" not in new
        open(f, "w").write(new)
