#!/usr/bin/env python3
"""Player sheets for Road Trip Baseball (Phase 3): every player look, every animation, 5 drawn directions.

Built on the owner-approved style sample (make_bb_sample.py: the Hoops look, the Kings' uniform, bat / glove props
and the batting, pitching and fielding key poses). The game draws the baseball itself, so it is never in a sheet.

Looks: LOOKS below, one per (team, fielding role). Team 0 = the Cornfield Kings (blue and gold: Deuce, Jojo, Tank and
six placeholder teammates until the owner picks them), team 1 = a red road-trip opponent. Faces and bodies come
from the Hoops players in crews.json; the uniform is replaced.

Sheet format (assets/players/format.json is the truth):
  - frames FW x FH art px, feet on row FEET_Y, body centre x FW/2
  - rows = drawn directions (yaw: 0 S facing the camera, 45 SE, 80 E, 135 NE, 180 N); the game mirrors SE/E/NE for
    SW/W/NW
  - columns = every animation of ANIMS in order, in pages of COLS_PER_PAGE columns: <look>_p<N>.png
  - indexed: each page is an 8-bit grayscale PNG whose value is a palette index (0 = transparent);
    palettes/<look>.png is the look's 256 x 1 RGBA palette (scripts/shaders/palette.gdshader draws it)
Usage:   python3 tools/art/make_bb_players.py [--only look,look] [--jobs N]
Output:  assets/players/format.json, <look>_p<N>.png, palettes/<look>.png, docs/art/players_preview_v1.png
Needs:   Pillow, numpy
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_bb_sample as B     # noqa: E402  (also installs the bat / glove props into pixel3d.build)

P, M, S = B.P, B.M, B.S
ROOT = B.ROOT
OUT = os.path.join(ROOT, "assets", "players")
FW, FH, FEET_Y = B.FW, B.FH, B.FEET_Y
ANK = B.ANK
DIRS = [("S", 0.0), ("SE", 45.0), ("E", 80.0), ("NE", 135.0), ("N", 180.0)]
COLS_PER_PAGE = 24

# (team, role) -> the Hoops player whose face and body this look uses
LOOKS = {
    (0, 0): "ud_deuce", (0, 1): "ud_tank", (0, 2): "blue_3", (0, 3): "blue_2", (0, 4): "ud_jojo",
    (0, 5): "mem_g1", (0, 6): "nol_g2", (0, 7): "sea_g1", (0, 8): "den_a1",
    (1, 0): "red_2", (1, 1): "red_1", (1, 2): "nol_a2", (1, 3): "chi_a1", (1, 4): "mem_g2",
    (1, 5): "ht_g2", (1, 6): "den_g1", (1, 7): "chi_g2", (1, 8): "la_g1",
}
NUMBERS = [1, 2, 3, 4, 6, 5, 7, 8, 9]   # ratings.gd's numbers by role (team 1: + 20)
TEAM_COLORS = [
    {"top_pal": "BLUE", "trim_pal": "GOLD", "shorts_pal": "GREYW", "shorts_trim": "BLUE", "sock_pal": "BLUE",
     "cap_pal": "BLUE", "brim_pal": "NAVY"},
    {"top_pal": "RED", "trim_pal": "WHITE", "shorts_pal": "GREYW", "shorts_trim": "RED", "sock_pal": "RED",
     "cap_pal": "RED", "brim_pal": "RED"},
]


def look_id(team, role):
    return "t%d_%s" % (team, ["p", "c", "1b", "2b", "ss", "3b", "lf", "cf", "rf"][role])


def load_looks():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "crews.json")) as f:
        pals = json.load(f)["palettes"]
    by_id = {p["id"]: p for p in M.load_players()}
    out = {}
    for (team, role), src in LOOKS.items():
        q = dict(by_id[src])
        for k, v in B.UNIFORM.items():
            q[k] = v
        colors = dict(TEAM_COLORS[team])
        for k in ("shoe_pal", "shoe_acc", "sole_pal"):
            colors[k] = "BLACK"
        for k, v in colors.items():
            q[k] = pals[v]
        q["number"] = NUMBERS[role] + team * 20
        q["id"] = look_id(team, role)
        out[q["id"]] = q
    return out


# ----------------------------------------------------------------------------- the animations
key = B.key


def stand_keys(d, k=0):
    hw = d["hw"]
    return key(0.93 - 0.01 * k, 4 + 2 * k, 0, (hw + 0.6, ANK, 0.3), (-hw - 0.6, ANK, -0.2),
               [2.6, 0.6 - 0.2 * k, 2.6], [-2.4, 0.4 - 0.2 * k, 2.2], glove=True, glove_n=(-0.3, 0.2, 1), head_up=6)


def ready_keys(d, k=0):
    hw = d["hw"]
    return key(0.74 - 0.02 * k, 28 + 2 * k, 0, (hw + 2.0, ANK, 0.5), (-hw - 2.0, ANK, 0.0),
               [1.6, -1.6 - 0.4 * k, 6.2], [-1.6, -1.4 - 0.4 * k, 5.8], glove=True, glove_n=(0, 0.3, 1), head_up=26)


def catch_frames(d):
    hw = d["hw"]
    f = lambda py, hl, hr, gn, hu: key(py, 6, 0, (hw + 1.0, ANK, 0.4), (-hw - 1.0, ANK, -0.2), hl, hr,
                                       glove=True, glove_n=gn, head_up=hu)
    return [f(0.92, [1.4, 9.0, 5.0], [-1.4, 8.2, 4.6], (0, 0.1, 1), 8),        # glove up in front of the chest
            f(0.95, [1.2, 15.0, 3.6], [-1.2, 14.0, 3.0], (0, -0.3, 1), -6),    # reaching up for a fly ball
            f(0.90, [0.6, 7.0, 3.0], [-0.6, 7.0, 3.2], (-0.6, 0, 0.6), 10)]    # squeezing it in to the chest


def bat_stance_frames(d):
    k = B.batting_keys(d)
    waggle = dict(k[0])
    waggle["hL"] = waggle["hL"] + np.array([0.4, 0.4, -0.3])
    waggle["hR"] = waggle["hR"] + np.array([0.4, 0.4, -0.3])
    waggle["bat"] = np.array([-0.35, 0.82, -0.45])
    return [k[0], waggle, B.mix(k[0], k[1], 0.6)]


def bat_load_frames(d):
    k = dict(B.batting_keys(d)[1])
    k["hL"] = k["hL"] + np.array([-0.8, 0.4, -1.0])   # hands back further: loaded for a power swing
    k["hR"] = k["hR"] + np.array([-0.8, 0.4, -1.0])
    k["twist"] = -26
    return [k]


def bunt_frames(d):
    hw = d["hw"]
    f = lambda y: key(0.80, 14, 55, (hw + 3.4, ANK, 1.2), (-hw - 2.4, ANK, 0.6), [1.8, y, 3.6], [0.6, y + 0.2, 4.6],
                      bat=(-0.15, 0.08, 1.0), head_yaw=20, poleL=(1, -0.6, 0.2), poleR=(-1, -0.6, 0.2))
    return [f(7.0), f(6.4)]


def slide_frames(d):
    hw = d["hw"]
    L = d["l1"] + d["l2"]
    f = lambda py, lean, z: key(py, lean, 0, (hw * 0.6, ANK + 0.3, z * L), (-hw * 0.6, ANK + 2.6, (z - 0.35) * L),
                                [3.4, 9.0, -1.0], [-3.4, 9.0, -1.0], head_up=24, fdL=(0.1, -0.3, 1), fdR=(-0.1, -0.3, 1),
                                poleL=(1, 0.5, -0.5), poleR=(-1, 0.5, -0.5))
    return [f(0.55, -20, 0.55), f(0.36, -42, 0.82), f(0.32, -48, 0.88)]


def lead_frames(d):
    # a runner's lead-off crouch: no glove, hands near the knees, ready to go either way
    hw = d["hw"]
    f = lambda py, lean: key(py, lean, 0, (hw + 2.2, ANK, 0.3), (-hw - 2.2, ANK, -0.1), [2.6, -2.6, 4.0],
                             [-2.6, -2.4, 3.8], head_up=24, poleL=(1, 0.3, -0.6), poleR=(-1, 0.3, -0.6))
    return [f(0.76, 26), f(0.74, 28)]


def celebrate_frames(d):
    hw = d["hw"]
    up = lambda py, y: key(py, 0, 0, (hw + 0.8, ANK, 0.2), (-hw - 0.8, ANK, 0.0), [3.4, y, 1.6], [-3.4, y, 1.6],
                           head_up=-10, poleL=(1, -0.4, 0.2), poleR=(-1, -0.4, 0.2))
    return [up(0.90, 15.5), up(0.80, 14.0), up(0.90, 16.5), up(0.84, 15.0)]


def key_anim(fn, glove=None):
    def make(p, dims):
        return [B.rig_to_pose(r, dims) for r in fn(dims)]
    return make


def run_anim(p, dims, n=10):
    out = []
    for k in range(n):
        pose, _ball = S.run_pose(k, dims, n)
        pose.pop("_root", None)
        out.append(pose)
    return out


ANIMS = [   # name, frames builder, frames per second (the game may scale it), loops
    ("idle", key_anim(lambda d: [stand_keys(d, 0), stand_keys(d, 1)]), 2.0, True),
    ("ready", key_anim(lambda d: [ready_keys(d, 0), ready_keys(d, 1)]), 2.5, True),
    ("run", run_anim, 18.0, True),
    ("bat_stance", key_anim(bat_stance_frames), 3.0, True),
    ("bat_load", key_anim(bat_load_frames), 1.0, False),
    ("bat_swing", key_anim(lambda d: B.sample_keys(B.batting_keys(d)[2:], 2)), 33.0, False),
    ("bunt", key_anim(bunt_frames), 4.0, True),
    ("pitch", key_anim(lambda d: B.sample_keys(B.pitching_keys(d), 2)), 20.0, False),
    ("throw", key_anim(lambda d: B.sample_keys(B.fielding_keys(d)[2:], 2)), 22.0, False),
    ("catch", key_anim(catch_frames), 8.0, False),
    ("scoop", key_anim(lambda d: B.sample_keys(B.fielding_keys(d)[:3], 1)), 10.0, False),
    ("slide", key_anim(slide_frames), 10.0, False),
    ("celebrate", key_anim(celebrate_frames), 6.0, True),
    ("lead", key_anim(lead_frames), 2.0, True),
]


# ----------------------------------------------------------------------------- render one look

def render_look(args):
    lid, p = args
    dims = S.body_dims(p)
    rows = []
    for _dname, yaw in DIRS:
        row = []
        for _name, build_fn, _fps, _loop in ANIMS:
            for pose in build_fn(p, dims):
                row.append(np.array(B.render_frame(p, pose, yaw)))
        rows.append(row)
    ncols = len(rows[0])
    # palette: every colour this look uses, index 0 = transparent
    colors = {}
    for row in rows:
        for fr in row:
            a = fr.reshape(-1, 4)
            for c in np.unique(a[a[:, 3] > 0][:, :3], axis=0):
                colors.setdefault(tuple(int(v) for v in c), len(colors) + 1)
    if len(colors) > 255:
        raise SystemExit("%s: %d colours, more than a palette holds" % (lid, len(colors)))
    lut = {c: i for c, i in colors.items()}
    pages = []
    npages = (ncols + COLS_PER_PAGE - 1) // COLS_PER_PAGE
    for pg in range(npages):
        c0 = pg * COLS_PER_PAGE
        cn = min(COLS_PER_PAGE, ncols - c0)
        idx = np.zeros((FH * len(DIRS), FW * cn), np.uint8)
        for r, row in enumerate(rows):
            for c in range(cn):
                fr = row[c0 + c]
                op = fr[:, :, 3] > 0
                ys, xs = np.nonzero(op)
                cell = idx[r * FH:(r + 1) * FH, c * FW:(c + 1) * FW]
                for y, x in zip(ys, xs):
                    cell[y, x] = lut[tuple(int(v) for v in fr[y, x, :3])]
        Image.fromarray(idx, "L").save(os.path.join(OUT, "%s_p%d.png" % (lid, pg)), optimize=True)
        pages.append("%s_p%d.png" % (lid, pg))
    pal = np.zeros((1, 256, 4), np.uint8)
    for c, i in colors.items():
        pal[0, i] = [c[0], c[1], c[2], 255]
    Image.fromarray(pal, "RGBA").save(os.path.join(OUT, "palettes", "%s.png" % lid))
    # a preview strip: S, E and N of a few frames, in colour
    prev = Image.new("RGBA", (FW * 6, FH), (0, 0, 0, 0))
    picks = [(0, 0), (2, 3), (2, 15), (0, 22), (1, 30), (4, 0)]
    for i, (r, c) in enumerate(picks):
        prev.alpha_composite(Image.fromarray(rows[r][min(c, ncols - 1)]), (i * FW, 0))
    return lid, pages, len(colors), ncols, prev


def main(argv):
    only = None
    jobs = 4
    for i, a in enumerate(argv):
        if a == "--only":
            only = set(argv[i + 1].split(","))
        if a == "--jobs":
            jobs = int(argv[i + 1])
    os.makedirs(os.path.join(OUT, "palettes"), exist_ok=True)
    looks = load_looks()
    todo = [(lid, p) for lid, p in looks.items() if only is None or lid in only]
    with Pool(jobs) as pool:
        results = pool.map(render_look, todo)
    fmt_path = os.path.join(OUT, "format.json")
    fmt = {"frame_w": FW, "frame_h": FH, "feet_y": FEET_Y, "cols_per_page": COLS_PER_PAGE,
           "dirs": [{"name": n, "yaw": y} for n, y in DIRS], "anims": {}, "looks": {}}
    if os.path.exists(fmt_path) and only is not None:
        with open(fmt_path) as f:
            fmt["looks"] = json.load(f).get("looks", {})
    col = 0
    p0 = next(iter(looks.values()))
    d0 = S.body_dims(p0)
    for name, build_fn, fps, loop in ANIMS:
        n = len(build_fn(p0, d0))
        fmt["anims"][name] = {"start": col, "frames": n, "fps": fps, "loop": loop}
        col += n
    for lid, pages, ncolors, ncols, _prev in results:
        fmt["looks"][lid] = {"pages": pages, "palette": "palettes/%s.png" % lid}
        print("%s: %d columns, %d colours, %d pages" % (lid, ncols, ncolors, len(pages)))
    with open(fmt_path, "w") as f:
        json.dump(fmt, f, indent=1)
    # preview of every look
    k = 2
    prev = Image.new("RGBA", (FW * 6 * k, FH * k * len(results)), (182, 132, 84, 255))
    for i, (lid, _pg, _n, _c, strip) in enumerate(sorted(results)):
        prev.alpha_composite(strip.resize((strip.width * k, strip.height * k), Image.NEAREST), (0, i * FH * k))
    os.makedirs(os.path.join(ROOT, "docs", "art"), exist_ok=True)
    prev.save(os.path.join(ROOT, "docs", "art", "players_preview_v1.png"))
    print("wrote assets/players (%d looks) and docs/art/players_preview_v1.png" % len(results))


if __name__ == "__main__":
    main(sys.argv[1:])
