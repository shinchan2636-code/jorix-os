"""Every word a person reads in Jorix OS is Australian English. Run: python3 tests/test_australian_english.py

Checks our own screens, guides and messages. Code words (CSS "color", "--center") and files copied from
Bazzite or Fedora are not ours to respell.
"""
import ast, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
AMERICAN = re.compile(r"(?<![-=\w./])(colors?|colored|favorites?|centers?|centered|gr[a]y|canceled|canceling|labeled|"
                      r"catalogs?|defense|behaviors?|neighbors?|honors?|fibers?|liters?|meters|traveling|modeling|"
                      r"license(?! key)|licenses|enrollment|fulfill|math|trash can|zip code|cell phone|"
                      r"\w+(?<!s)(?<!pr)(?<!se)iz(?:e|ed|es|ing|ation|ations))\b", re.I)
OK = {"size", "sized", "resize", "resized", "prize", "seize", "capsize"}
bad = []


def check(where, text):
    for m in AMERICAN.finditer(text):
        if m[0].lower() not in OK:
            bad.append(f"{where}: {m[0]}")


for f in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")), *sorted((ROOT / ".github/ISSUE_TEMPLATE").glob("*.yml")),
          *sorted((ROOT / "system_files/usr/share/jorix").glob("*")), *sorted((ROOT / "system_files").rglob("*.desktop"))]:
    if f.name != "UPSTREAM-TEMPLATE-README.md" and f.is_file():   # Bazzite's own page, kept for reference
        check(f.name, re.sub(r"`[^`]*`|\(https?://[^)]*\)|\([^)]*LICENSE[^)]*\)", "", f.read_text()))
for f in [*sorted((ROOT / "system_files/usr/libexec").glob("jorix*")), *sorted((ROOT / "system_files/usr/bin").glob("jorix*"))]:
    text = f.read_text()
    if text.startswith("#!/usr/bin/python3") or f.suffix == ".py":
        for node in ast.walk(ast.parse(text)):   # only what is said to a person, not the code
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and "px;" not in node.value:
                check(f.name, node.value)
    else:
        check(f.name, text)
if bad:
    sys.exit("American spelling:\n" + "\n".join(bad))
print("ok")
