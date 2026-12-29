"""Collatz conjecture paths for all starting numbers below 10^6, drawn as a tree rooted at 1.

Saves the figure in two formats: collatz-1mln.pdf (A4 landscape) and
collatz-1mln-16x9.png. Takes under a minute, most of it for drawing the 2.2M edges twice.
"""

import logging
import math
import urllib.request
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, patheffects
from matplotlib.collections import LineCollection
from matplotlib.textpath import TextPath

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

# ----------------------------------------------------------------------------- settings
EVEN_DEG = 7.0     # left turn into an even node
ODD_DEG = 11.5     # right turn into an odd node
START_DEG = None   # heading of the root; None = rotate so the cloud runs horizontally

# Source Serif 4 (Open Font License), downloaded from the Google Fonts repository on the
# first run and kept next to this script. The URL is pinned to a commit so it stays valid.
FONT_FILE = Path(__file__).resolve().parent / "SourceSerif4.ttf"
FONT_URL = ("https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9"
            "/ofl/sourceserif4/SourceSerif4%5Bopsz,wght%5D.ttf")


def load_font():
    """Register the font and return its name; fall back to matplotlib's own serif font."""
    try:
        if not FONT_FILE.exists():
            with urllib.request.urlopen(FONT_URL, timeout=30) as response:
                data = response.read()
            FONT_FILE.write_bytes(data)
        font_manager.fontManager.addfont(FONT_FILE)
        return font_manager.FontProperties(fname=FONT_FILE).get_name()
    except (OSError, RuntimeError) as e:
        print(f"Could not load {FONT_FILE.name} ({e}); using DejaVu Serif instead")
        return "DejaVu Serif"


FONT = load_font()
plt.rcParams["mathtext.fontset"] = "custom"
plt.rcParams["mathtext.rm"] = FONT

N_MAX = 1_000_000  # all starting numbers below this number

# Width and colour of an edge are both linear functions of
#     g = (log(count) / log(max count))**2,
# where count is the number of paths using the edge; g is 0 for a single path and 1 for
# the trunk. The square keeps moderately used edges thin and light, so that the really
# heavily used ones stand out.
#     width  = LW_MIN + (LW_MAX - LW_MIN) * g
#     colour = magma(C_LIGHT * (1 - g))
LW_MAX = 2.5            # LW_MIN is set for each page format below, as lw_min (relative to the tree, ~0.2 in both)
C_LIGHT = 0.81          # palest colour; low enough for single paths to show on the background
BACKGROUND = "#f6f0dc"

# Page formats. Text and tree have the same size in both, up to "scale".
#   figsize      page width and height in inches
#   scale        enlarges everything: page, tree, text, and line widths
#   lw_min       width of the thinnest lines on the final page, in points; office printers
#                turn pale lines much thinner than 0.3 pt into dots
#   dpi          resolution; 16x9 is for social media (Bluesky: at most 4000 px and 2 000 000 bytes)
#   ax_rect      area for the tree: left, bottom, width, height (figure coordinates, 0..1)
#   text_x       left edge of the title and right edge of the description (0..1)
#   text_y       vertical centre of both text columns (0..1)
FORMATS = {
    # exact A4 size (297 mm wide), for printing: text is vector, only the tree is a bitmap
    "collatz-1mln.pdf": dict(figsize=(8, 8 / math.sqrt(2)), scale=297 / 25.4 / 8, lw_min=0.3, dpi=600,
                             ax_rect=[0.01, 0.19, 0.98, 0.80],
                             text_x=(0.08, 0.92), text_y=0.105),
    "collatz-1mln-16x9.png": dict(figsize=(9.6, 5.4), scale=1, lw_min=0.2, dpi=250,
                                  ax_rect=[0.0917, 0.21, 0.8167, 0.75],
                                  text_x=(0.13, 0.87), text_y=0.105),
}
XLIM = (-2.2, 47)                   # tree: data range, with room for the labels on the right
URL_MARGIN = 0.1875                 # distance of the link from the right page edge, in inches (before scaling)
LABEL_SIZE = 6.5                    # node labels: font size, in points
LABEL_PITCH = 7.8                   # node labels: distance between baselines, in points
LINE_PITCH = 10                     # description: distance between baselines, in points

TITLE = "Collatz conjecture paths"
URL = "github.com/dkobak/collatz-viz"
SUBTITLE = "for all starting numbers below 1 million"
DESCRIPTION = f"""Starting from the tree root, the path turns left by {EVEN_DEG:g}° to even nodes
and right by {ODD_DEG:g}° to odd nodes. The length of each edge scales as 1 over
the logarithm of its node further from the root. The color and the thickness
scale linearly with the squared logarithm of how often the edge was traversed."""

# Node labels: (number, text, dx, dy, horizontal alignment), offsets in data units.
LABELS = [
    # trunk and highways
    (1, "1", -0.35, 0, "right"),
    (16, "16", -0.2, -0.62, "center"),
    (40, "40", 0, -0.6, "center"),
    (22, "22", 0, -0.6, "center"),
    (130, "130", 0, -0.6, "center"),
    (9232, "9232", 0, -0.6, "center"),
    (94, "94", 0, -0.6, "center"),
    (27, "27\nthe smallest number\nto climb over 1000", -0.27, -1.28, "left"),
    (2**19, r"2$^{19}$", -0.12, 0.5, "center"),
    # paths that stick out the most, left to right
    (842407, "842\u2009407", 0, 0.45, "center"),
    (879975, "879\u2009975", 0.4, 0, "left"),
    (886953, "886\u2009953", 0.4, 0, "left"),
    (626331, "626\u2009331\nthe longest to stay\nabove its start", 0.4, 0, "left"),
    (906175, "906\u2009175", 0, 0.45, "center"),
    (837799, "837\u2009799\nthe longest path,\n524 steps", 0.4, 0, "left"),
    (796095, "796\u2009095", 0.4, 0, "left"),
    (910107, "910\u2009107", 0.4, 0, "left"),
    (934299, "934\u2009299", 0.4, 0, "left"),
]

# Labels of paths that end inside the dense core, placed outside it and connected to the
# end of the path by a thin line: (number, text, label position, start of the line), in data
# units. Their line colour would be invisible there, so they get a darker one.
LEADER_LABELS = [
    (704511, "704\u2009511\nthe highest climb,\nto 56\u2009991\u2009483\u2009520", (6.9, 15.2), (9.75, 14.1)),
]
LEADER_COLOR = plt.cm.magma(0.42)


# ----------------------------------------------------------------------------- tree
def build_tree(starts):
    """Node values, parent indices, depths, and how many starts pass through each node.

    Each number has exactly one successor, so an edge n -> T(n) is identified by n.
    Walks stop at the first number already in the tree. Indices satisfy parent[i] < i.
    counts[i] = number of starting values whose trajectory passes through node i,
    i.e. how often the edge i -> parent[i] was traversed.
    Exact integer arithmetic (Python ints), so no float or int64 overflow issues.
    """
    index, values, parent, depth = {1: 0}, [1], [-1], [0]
    starts = [int(s) for s in starts if s >= 1]  # 0 would loop forever (0 -> 0)
    for n in starts:
        path = []
        while n not in index:
            path.append(n)
            n = n >> 1 if n & 1 == 0 else 3 * n + 1
        p = index[n]
        d = depth[p]
        for m in reversed(path):
            d += 1
            index[m] = len(values)
            values.append(m)
            parent.append(p)
            depth.append(d)
            p = index[m]

    parent = np.asarray(parent, dtype=np.int64)
    depth = np.asarray(depth, dtype=np.int64)

    # node indices grouped by depth; used for counts and for the layout
    order = np.argsort(depth, kind="stable")
    bounds = np.searchsorted(depth[order], np.arange(depth.max() + 2))
    levels = [order[bounds[d]:bounds[d + 1]] for d in range(depth.max() + 1)]

    counts = np.zeros(len(values), dtype=np.int64)
    np.add.at(counts, [index[s] for s in starts], 1)
    for lvl in reversed(levels[1:]):  # leaves first: push counts up to parents
        np.add.at(counts, parent[lvl], counts[lvl])

    return dict(values=values, index=index, parent=parent, depth=depth,
                counts=counts, levels=levels)


def layout(tree, even_deg, odd_deg, start_deg=0.0):
    """Turn left by even_deg into an even node and right by odd_deg into an odd one;
    each edge has length 1 / ln(node further from the root)."""
    values, parent = tree["values"], tree["parent"]
    is_even = np.fromiter((v & 1 == 0 for v in values), dtype=bool, count=len(values))
    log_v = np.fromiter((math.log(v) for v in values), dtype=float, count=len(values))
    log_v[0] = 1.0  # the root has no incoming edge
    turn = np.where(is_even, np.deg2rad(even_deg), -np.deg2rad(odd_deg))
    seg_len = 1 / log_v

    angle = np.zeros(len(values))
    angle[0] = np.deg2rad(start_deg)
    x = np.zeros(len(values))
    y = np.zeros(len(values))
    for lvl in tree["levels"][1:]:
        p = parent[lvl]
        angle[lvl] = angle[p] + turn[lvl]
        x[lvl] = x[p] + np.cos(angle[lvl]) * seg_len[lvl]
        y[lvl] = y[p] + np.sin(angle[lvl]) * seg_len[lvl]
    return x, y, angle


def horizontal_start(tree, even_deg, odd_deg):
    """Root heading that makes the line from the root to the ink centroid horizontal."""
    x, y, _ = layout(tree, even_deg, odd_deg)
    w = np.r_[0, 1 / np.log(np.asarray(tree["values"][1:], dtype=float))]  # edge lengths
    return -math.degrees(math.atan2((w * y).sum(), (w * x).sum()))


# ----------------------------------------------------------------------------- figure
def add_label(ax, x, y, label, ha, color, scale):
    """Label vertically centred at (x, y). Lines are placed one by one, because the line
    spacing of multi-line text differs between matplotlib versions."""
    lines = label.split("\n")
    halo = [patheffects.withStroke(linewidth=1.6 * scale, foreground=BACKGROUND)]  # readable over lines
    for k, line in enumerate(lines):
        offset = ((len(lines) - 1) / 2 - k) * LABEL_PITCH - LABEL_SIZE / 3  # digits are ~2/3 em high
        ax.annotate(line, (x, y), xytext=(0, offset * scale), textcoords="offset points", ha=ha,
                    va="baseline", fontsize=LABEL_SIZE * scale, family=FONT, color=color,
                    path_effects=halo, zorder=5)


def add_page_text(fig, text_x, text_y, scale):
    """Title and subtitle on the left (centred on each other), description on the right.

    Both columns span exactly the same height: the letter tops of their first lines and
    the baselines of their last lines are aligned. This uses the actual letter shapes,
    because text boxes include font-dependent empty space above and below the letters.
    """
    def pt(points):  # points -> figure fraction, vertically
        return points * scale / 72 / fig.get_figheight()

    def letter_height(size):
        prop = font_manager.FontProperties(family=FONT)
        return pt(TextPath((0, 0), "l", size=size, prop=prop).get_extents().y1)

    def x_range(t):
        box = t.get_window_extent(fig.canvas.get_renderer())
        return box.transformed(fig.transFigure.inverted()).intervalx

    title_size, subtitle_size, text_size = 19, 9.5, 7
    lines = DESCRIPTION.split("\n")
    height = letter_height(text_size) + pt(LINE_PITCH) * (len(lines) - 1)
    top, bottom = text_y + height / 2, text_y - height / 2

    title = fig.text(text_x[0], top - letter_height(title_size), TITLE, family=FONT,
                     fontsize=title_size * scale, color=plt.cm.magma(0.19))
    fig.text(x_range(title).mean(), bottom, SUBTITLE, family=FONT, fontsize=subtitle_size * scale,
             ha="center", color=plt.cm.magma(0.47))

    texts = [fig.text(0, bottom + pt(LINE_PITCH) * k, line, family=FONT, fontsize=text_size * scale,
                      color=plt.cm.magma(0.65)) for k, line in enumerate(reversed(lines))]
    left = text_x[1] - max(np.ptp(x_range(t)) for t in texts)
    for t in texts:
        t.set_x(left)

    # vertical link along the right page edge, above the footer
    fig.text(1 - URL_MARGIN * scale / fig.get_figwidth(), top + pt(16), URL, family=FONT,
             fontsize=LABEL_SIZE * scale, rotation=90, ha="right", va="bottom", color=plt.cm.magma(C_LIGHT))


def main():
    tree = build_tree(range(1, N_MAX))
    start = horizontal_start(tree, EVEN_DEG, ODD_DEG) if START_DEG is None else START_DEG
    x, y, _ = layout(tree, EVEN_DEG, ODD_DEG, start)
    parent, index = tree["parent"], tree["index"]

    g = (np.log(tree["counts"]) / np.log(tree["counts"].max())) ** 2
    colors = plt.cm.magma(C_LIGHT * (1 - g))

    child = 1 + np.argsort(g[1:], kind="stable")  # light/thin edges first, heavy ones on top
    segs = np.stack([np.c_[x[parent[child]], y[parent[child]]], np.c_[x[child], y[child]]], axis=1)

    for fname, page in FORMATS.items():
        scale, lw_min = page["scale"], page["lw_min"]
        widths = lw_min + (LW_MAX * scale - lw_min) * g
        fig = plt.figure(figsize=[size * scale for size in page["figsize"]])
        ax = fig.add_axes(page["ax_rect"])
        ax.add_collection(LineCollection(segs, linewidths=widths[child], colors=colors[child],
                                         capstyle="round", zorder=1, rasterized=True))
        ax.autoscale_view()
        ax.set_xlim(*XLIM)
        ax.set_aspect("equal")
        ax.axis("off")

        for num, s, dx, dy, ha in LABELS:
            i = index[num]
            add_label(ax, x[i] + dx, y[i] + dy, s, ha, colors[i], scale)

        for num, s, (tx, ty), (lx, ly) in LEADER_LABELS:
            i = index[num]
            ax.plot([lx, x[i]], [ly, y[i]], color=LEADER_COLOR, lw=0.4 * scale, zorder=4)
            ax.plot(x[i], y[i], "o", ms=1.8 * scale, mew=0, color=LEADER_COLOR, zorder=4)
            add_label(ax, tx, ty, s, "left", LEADER_COLOR, scale)

        add_page_text(fig, page["text_x"], page["text_y"], scale)
        fig.savefig(fname, dpi=page["dpi"], facecolor=BACKGROUND)
        plt.close(fig)
        print(f"{fname}: {N_MAX - 1:,} starts, {len(parent) - 1:,} edges")


if __name__ == "__main__":
    main()
