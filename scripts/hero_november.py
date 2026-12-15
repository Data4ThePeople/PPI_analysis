"""Hero for ppi-november-2026: the machinery and vehicle wholesaling margin index as a farm hill.

The hill ends at the last month of data; the tractor works the field below the
ridge and is not placed on the line.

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

    ax = fig.add_axes([0.0, 0.0, 1.0, 0.70])
    ax.set_facecolor("none")
    x0, x1 = xs[0] - 0.35, xs[-1] + 2.1
    ax.set_xlim(x0, x1)
    ax.set_ylim(YLO, YHI)
    ax.set_axis_off()

    # Distant hills, decoration only, behind the data hill.
    far_x = np.linspace(x0, x1, 200)
    far_y = 112 + 6 * np.sin((far_x - x0) * 1.3) + 4 * np.sin((far_x - x0) * 3.1)
    ax.fill_between(far_x, YLO, far_y, color="#a9c99a", zorder=1)

    # The data hill: everything under the real index line.
    hx = np.r_[x0, xs[0], xs]          # the hill ends at the last month: no ground past the data
    hy = np.r_[ys[0], ys[0], ys]
    poly = Polygon(np.column_stack([np.r_[hx, xs[-1], x0], np.r_[hy, YLO, YLO]]), closed=True,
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

    # Tractor working the field below the ridge, decoration only (not on the data line).
    tractor(ax, 2024.55, 84, 0, 165)
    ax.text(xs[-1] + 0.1, now, f"{now:.1f}\n{month_label(MONTH)}", ha="left", va="center", fontsize=30,
            fontweight="bold", color="#1b1b1b", zorder=11, linespacing=1.05)
    ax.plot([xs[-1]], [now], "o", color="#1b1b1b", ms=9, zorder=6)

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
