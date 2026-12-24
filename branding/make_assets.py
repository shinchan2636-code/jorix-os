#!/usr/bin/env python3
"""Builds the Jorix OS branding files from the owner's brand board.

Run from the repo root:  python3 branding/make_assets.py
Needs: pillow, pillow-jxl-plugin, numpy, scipy, opencv-python.

shortcut: logos are cropped from a 1536x1024 raster board, so they are soft above
~256 px. Replace with vector or high-resolution originals when available.
"""
import base64, io, json, os
import numpy as np, cv2
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYS = os.path.join(ROOT, "system_files", "usr", "share")
board = Image.open(os.path.join(ROOT, "branding/source/jorix-os-brand-board.png")).convert("RGB")

# Palette from the brand board
NAVY, BLUE, CYAN, RED, GOLD, LIGHT = "#0B1F4D", "#0077FF", "#00D4FF", "#E53935", "#FFC107", "#F3F6FB"
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32)

def cut_background(img, tol):
    """Make the background transparent: only pixels connected to the border and
    close to the border colour are removed, so white inside the logo is kept."""
    a = np.asarray(img).astype(np.int16)
    bg = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), axis=0)
    near = np.abs(a - bg).sum(axis=2) < tol
    lab, _ = ndimage.label(near)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    mask = np.isin(lab, edge[edge > 0])
    alpha = np.where(mask, 0, 255).astype(np.uint8)
    alpha = cv2.GaussianBlur(alpha, (0, 0), 0.8)          # soften the cut edge
    out = np.dstack([np.asarray(img), alpha])
    ys, xs = np.where(alpha > 8)
    return Image.fromarray(out, "RGBA").crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))

def square(img, size, pad=0.0):
    side = int(max(img.size) * (1 + pad))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(img, ((side - img.width) // 2, (side - img.height) // 2), img)
    return canvas.resize((size, size), Image.LANCZOS)

def save(img, *parts):
    path = os.path.join(SYS, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return path

def svg_wrap(img, *parts):
    """An SVG that embeds the PNG, for icon names the desktop looks up as .svg."""
    buf = io.BytesIO(); img.save(buf, "PNG")
    data = base64.b64encode(buf.getvalue()).decode()
    s = img.width
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{s}" height="{s}" viewBox="0 0 {s} {s}">'
           f'<image width="{s}" height="{s}" xlink:href="data:image/png;base64,{data}"/></svg>\n')
    path = os.path.join(SYS, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(svg)

mark = cut_background(board.crop((160, 50, 740, 550)), tol=30)      # full colour logo mark
tile = cut_background(board.crop((1132, 520, 1324, 712)), tol=60)   # white J on navy tile
app  = cut_background(board.crop((886, 510, 1112, 716)), tol=60)    # full colour app icon

# About-this-system logo and boot splash watermark
save(square(mark, 256), "pixmaps", "system-logo-white.png")
save(square(mark, 160), "plymouth", "themes", "spinner", "watermark.png")

# Start menu / distributor icons. Small sizes use the simple J tile so it stays readable.
for size in (16, 22, 24, 32, 36, 48, 96, 256):
    src = tile if size <= 48 else app
    save(square(src, size), "icons", "hicolor", f"{size}x{size}", "bazzite-logo-icon.png")
for name in ("places/distributor-logo", "places/distributor-logo-white", "places/start-here",
             "places/bazzite-logo", "places/bazzite-logo-white", "places/bazzite-logo-le",
             "apps/start-here"):
    svg_wrap(square(tile, 128), "icons", "hicolor", "scalable", name + ".svg")
save(square(app, 256), "icons", "hicolor", "256x256", "apps", "jorix-os.png")
save(square(app, 256), "icons", "hicolor", "256x256", "apps", "au.com.jrcomtech.JorixWelcome.png")

# Live installer: window logo and icon
INST = os.path.join(ROOT, "installer/system_files/overrides/usr/share")
word = cut_background(board.crop((50, 60, 815, 665)), tol=30)      # mark above "JORIX OS"
badge = Image.new("RGBA", (word.width * 3, word.height), (0, 0, 0, 0))
badge.paste(word, (0, 0), word)                                     # the badge box is wide, logo sits left
badge.resize((900, round(900 * badge.height / badge.width)), Image.LANCZOS).save(
    os.path.join(INST, "cockpit/branding/fedora/logo.png"))
icon = square(app, 128)
for d in ("scalable", "48x48"):
    svg_wrap(icon, os.path.relpath(INST, SYS), "icons", "hicolor", d, "apps", "org.fedoraproject.AnacondaInstaller.svg")

# Wallpaper in the brand colours, drawn at quarter size then enlarged.
W, H = 960, 540
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = x / W, y / H
img = np.zeros((H, W, 3), np.float32)
img += rgb("#050B1F") * (1 - v[..., None]) + rgb(NAVY) * v[..., None]
img += rgb("#0A2E8A") * (np.clip(1.2 - np.hypot(u - 0.75, v - 0.15) * 1.6, 0, 1) ** 2)[..., None] * 0.55
def wave(phase, amp, base, tilt): return base + tilt * u + amp * np.sin(u * 2 * np.pi * 0.85 + phase)
for phase, amp, base, tilt, col, width, gain in (
        (0.4, 0.10, 0.62, -0.10, BLUE, 0.20, 0.55),
        (1.1, 0.12, 0.70, -0.16, "#0A49D6", 0.26, 0.50),
        (0.7, 0.11, 0.66, -0.13, CYAN, 0.012, 0.85),
        (1.6, 0.09, 0.78, -0.20, CYAN, 0.008, 0.45)):
    d = v - wave(phase, amp, base, tilt)
    if width > 0.05:   # soft filled band below the curve
        band = np.clip(d / width, 0, 1) * np.exp(-np.clip(d, 0, None) / width)
        img += rgb(col) * band[..., None] * gain * 2.2
    else:              # thin bright line along the curve
        img += rgb(col) * np.exp(-(d / width) ** 2)[..., None] * gain
main = wave(0.7, 0.11, 0.66, -0.13)
glow = np.exp(-((u - 0.86) / 0.16) ** 2) * np.exp(-((v - main) / 0.07) ** 2)
img += rgb(GOLD) * glow[..., None] * 0.95 + rgb("#FF8A00") * (glow ** 2)[..., None] * 0.35
big = cv2.resize(np.clip(img, 0, 255), (3840, 2160), interpolation=cv2.INTER_CUBIC)
big += np.random.default_rng(7).normal(0, 0.8, big.shape).astype(np.float32)   # dither against banding
wall = Image.fromarray(np.clip(big, 0, 255).astype(np.uint8), "RGB")
wp = os.path.join(SYS, "wallpapers", "JorixOS")
os.makedirs(os.path.join(wp, "contents", "images"), exist_ok=True)
wall.save(os.path.join(wp, "contents", "images", "3840x2160.jpg"), quality=92)
# Bazzite's default wallpaper file is /usr/share/wallpapers/convergence.jxl; ship ours under that name.
import pillow_jxl  # noqa: F401  (registers the JXL format with Pillow)
wall.save(os.path.join(SYS, "wallpapers", "convergence.jxl"), quality=92)
json.dump({"KPlugin": {"Id": "JorixOS", "Name": "Jorix OS", "License": "CC-BY-SA-4.0",
                       "Authors": [{"Name": "JrComTech"}]}},
          open(os.path.join(wp, "metadata.json"), "w"), indent=2)

# self-check
assert mark.getchannel("A").getextrema() == (0, 255)
assert np.asarray(mark)[..., 3].mean() > 60, "logo mark was mostly erased"
print("ok", mark.size, tile.size, app.size)
