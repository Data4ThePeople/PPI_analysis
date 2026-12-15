"""Hero for ppi-november-2026: the machinery and vehicle wholesaling margin index as a farm hill.

The sun carries the Data 4 The People "D" from the site icon
(images/d4tp-d-icon-512.png, copied from the site's android-chrome-512x512.png).

The ridge line is the real index (WPU571103), every month from its start in
May 2019 to the release month, read from the BLS flat files. The hill fill,
field rows, dirt track, sky and tractor are decoration. The two labeled values
(April 2026 peak, November 2026) and the 20% fall in the title are real values
from the series. No axis and no small text, so it reads at hero size.
Writes posts/ppi-november-2026/images/ppi-november-2026-hero-1680x1080.png and
the same image as -hero-source.png.
"""
from __future__ import annotations

import math
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402
from matplotlib.transforms import Affine2D, IdentityTransform  # noqa: E402

from common import ROOT, TARGET
from takeaways import month_label, raw_levels, xpos

SLUG = "ppi-november-2026"
MONTH = f"{TARGET[0]}-{TARGET[1]:02d}"
OUT = ROOT / "posts" / SLUG / "images"
W, H, DPI = 1680, 1080, 100
YLO, YHI = 60, 175

plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "text.parse_math": False})


def gradient(ax, extent, top, bottom, clip=None, z=0):
    g = np.linspace(0, 1, 256)[:, None]
    c0, c1 = np.array(matplotlib.colors.to_rgb(top)), np.array(matplotlib.colors.to_rgb(bottom))
    img = (c0 + (c1 - c0) * g[..., None]) * np.ones((1, 2, 1))
    im = ax.imshow(img, extent=extent, aspect="auto", origin="upper", zorder=z, interpolation="bicubic")
    if clip is not None:
        im.set_clip_path(clip)
    return im


def tractor(ax, x0, y0, ang_deg, length_px):
    """A farm tractor with its rear wheel touching data point (x0, y0), tilted by ang_deg, facing right."""
    px, py = ax.transData.transform((x0, y0))
    L = length_px
    tr = Affine2D().translate(-0.18, 0).scale(L).rotate_deg(ang_deg).translate(px, py) + IdentityTransform()
    body, dark, glass = "#C8322B", "#7a1d18", "#cfe8f5"
    # Unit coordinates: x 0..1 along the ground, y up; rear wheel center at (0.18, 0.20), radius 0.20.
    parts = [
        Polygon([(0.30, 0.22), (0.30, 0.42), (0.95, 0.42), (1.00, 0.36), (1.00, 0.22)], closed=True,
                fc=body, ec=dark, lw=1.5),                                                   # hood and body
        Rectangle((0.92, 0.25), 0.08, 0.10, fc="#d9d9d9", ec=dark, lw=1),                    # grille
        Polygon([(0.06, 0.40), (0.06, 0.82), (0.40, 0.82), (0.40, 0.40)], closed=True,
                fc="none", ec="#2b2b2b", lw=3),                                             # cab frame
        Polygon([(0.09, 0.44), (0.09, 0.79), (0.37, 0.79), (0.37, 0.44)], closed=True,
                fc=glass, ec="none", alpha=0.85),                                           # cab glass
        Rectangle((0.02, 0.82), 0.42, 0.05, fc=body, ec=dark, lw=1),                         # roof
        Rectangle((0.70, 0.42), 0.035, 0.20, fc="#3a3a3a", ec="none"),                       # exhaust stack
        Rectangle((0.06, 0.22), 0.30, 0.18, fc=body, ec=dark, lw=1),                         # fender base
    ]
    for p in parts:
        p.set_transform(tr)
        p.set_zorder(9)
        ax.add_artist(p)
    for (cx, cy, r) in ((0.18, 0.20, 0.20), (0.82, 0.12, 0.12)):                        # rear big, front small
        for rr, fc in ((r, "#1b1b1b"), (r * 0.55, "#f2c94c"), (r * 0.18, "#7a6a1a")):
            ax.add_artist(Circle((cx, cy), rr, fc=fc, ec="none", transform=tr, zorder=10))
    for k in range(12):                                                                   # rear tire treads
        a = 2 * math.pi * k / 12
        ax.add_artist(Circle((0.18 + 0.20 * math.cos(a), 0.20 + 0.20 * math.sin(a)), 0.025, fc="#1b1b1b",
                             ec="none", transform=tr, zorder=10))


def sun(bg, cx, cy, r_px):
    """A sun in the sky with the Data 4 The People "D" (from the site icon) inside it, in figure fractions."""
    import matplotlib.image as mpimg
    rx, ry = r_px / W, r_px / H
    for k in range(16):                                                                 # rays
        a = 2 * math.pi * k / 16
        r0, r1 = 1.18, 1.45 if k % 2 == 0 else 1.32
        bg.plot([cx + rx * r0 * math.cos(a), cx + rx * r1 * math.cos(a)],
                [cy + ry * r0 * math.sin(a), cy + ry * r1 * math.sin(a)],
                color="#f2b51b", lw=5, solid_capstyle="round", zorder=1)
    bg.add_patch(matplotlib.patches.Ellipse((cx, cy), 2 * rx * 1.08, 2 * ry * 1.08, fc="#ffe9a6", ec="none", zorder=1))
    bg.add_patch(matplotlib.patches.Ellipse((cx, cy), 2 * rx, 2 * ry, fc="#f9c93c", ec="none", zorder=1.1))
    icon = mpimg.imread(str(OUT / "d4tp-d-icon-512.png"))[..., :3]
    white = icon.mean(axis=2)                                                           # the D is white on black
    rgba = np.zeros(icon.shape[:2] + (4,))
    rgba[..., :3] = matplotlib.colors.to_rgb("#0b2545")
    rgba[..., 3] = np.clip((white - 0.15) / 0.7, 0, 1)
    # Trim the icon's black frame: keep the central 76% so the D fills the sun.
    n = rgba.shape[0]
    c0, c1 = int(n * 0.12), int(n * 0.88)
    rgba = rgba[c0:c1, c0:c1]
    h = 0.80                                                                            # D box as a share of the sun diameter
    bg.imshow(rgba, extent=(cx - rx * h, cx + rx * h, cy - ry * h, cy + ry * h), zorder=1.2,
              interpolation="lanczos", aspect="auto")


def main():
    lv = raw_levels("WPU571103")
    months = [m for m in sorted(lv) if m <= MONTH]
    xs = np.array([xpos(m) for m in months])
    ys = np.array([lv[m] for m in months])
    pk = months[int(ys.argmax())]
    peak, now = lv[pk], lv[MONTH]
    drop = (now / peak - 1) * 100

    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    bg = fig.add_axes([0, 0, 1, 1])
    bg.set_axis_off()
    bg.set_xlim(0, 1); bg.set_ylim(0, 1)
    gradient(bg, (0, 1, 0, 1), "#6fa8dc", "#eaf3fb", z=0)                               # daytime sky
    sun(bg, cx=0.92, cy=0.845, r_px=80)

    ax = fig.add_axes([0.0, 0.0, 1.0, 0.70])
    ax.set_facecolor("none")
    x0, x1 = xs[0] - 0.35, xs[-1] + 1.75
    ax.set_xlim(x0, x1)
    ax.set_ylim(YLO, YHI)
    ax.set_axis_off()

    # Distant hills, decoration only, behind the data hill.
    far_x = np.linspace(x0, x1, 200)
    far_y = 112 + 6 * np.sin((far_x - x0) * 1.3) + 4 * np.sin((far_x - x0) * 3.1)
    ax.fill_between(far_x, YLO, far_y, color="#a9c99a", zorder=1)

    # The data hill: everything under the real index line.
    hx = np.r_[x0, xs[0], xs, x1]
    hy = np.r_[ys[0], ys[0], ys, ys[-1]]
    poly = Polygon(np.column_stack([np.r_[hx, x1, x0], np.r_[hy, YLO, YLO]]), closed=True,
                   transform=ax.transData, fc="none", ec="none")
    ax.add_patch(poly)
    gradient(ax, (x0, x1, YLO, YHI), "#7fb069", "#3d6b35", clip=poly, z=2)
    for k in range(1, 9):                                                               # plowed field rows
        ax.plot(hx, hy - k * 9, color="#2f5529", alpha=0.25, lw=2, zorder=2.5)

    # Dirt track along the real line.
    ax.plot(xs, ys, color="#8b6b43", lw=12, zorder=4, solid_joinstyle="round", solid_capstyle="round")
    ax.plot(xs, ys, color="#b08d5e", lw=4, zorder=4.5, solid_joinstyle="round")

    # Labels: the peak and the latest month, real values.
    xp = xpos(pk)
    ax.plot([xp, xp], [peak + 2, peak + 9], color="#1b1b1b", lw=2, zorder=6)
    ax.text(xp, peak + 10, f"{peak:.1f}\n{month_label(pk)}", ha="center", va="bottom", fontsize=30,
            fontweight="bold", color="#1b1b1b", zorder=7, linespacing=1.05)

    # Tractor parked level where the track ends, rear wheel on the November point.
    xa, ya = xpos(MONTH), now
    tractor(ax, xa + 0.32, ya, 0, 150)   # parked just past November so the end of the line shows
    ax.text(xa + 0.75, ya + 26, f"{now:.1f}\n{month_label(MONTH)}", ha="center", va="bottom", fontsize=30,
            fontweight="bold", color="#1b1b1b", zorder=11, linespacing=1.05)

    fig.text(0.05, 0.93, "Wholesalers' margins on machinery", fontsize=56, color="#0b2545", fontweight="bold",
             va="top")
    fig.text(0.05, 0.845, f"fell {abs(drop):.0f}% from their April peak", fontsize=56, color="#0b5cab",
             fontweight="bold", va="top")
    fig.text(0.05, 0.765, f"Six takeaways from the {month_label(MONTH)} PPI", fontsize=32, color="#15181c",
             va="top")

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{SLUG}-hero-1680x1080.png"
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    shutil.copyfile(out, OUT / f"{SLUG}-hero-source.png")
    print("wrote", out.relative_to(ROOT), f"peak {pk} {peak} now {now} drop {drop:.2f}%")


if __name__ == "__main__":
    main()
