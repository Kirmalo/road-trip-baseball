#!/usr/bin/env python3
"""Baseball art style sample v1 (Phase 3): the Road Trip Hoops player look, dressed and posed for baseball.

Uses the Hoops art pipeline unchanged (copied from Road Trip Hoops: pixel3d.py renders posed 3D body parts into
pixel art in the 3/4 view; make_players.py loads the players' parts from crews.json; make_anim_sample.py has the
leg IK and hand-target helpers). This script only adds:
  - a baseball uniform for the Hoops crew (button tee jersey, cap, pants to the calf, high socks, cleats),
  - props attached to the hands: a bat, a glove and a baseball (extra 3D parts, wrapped around pixel3d.build),
  - four baseball moves as key poses with smooth in-betweens: batting (stance, load, stride, swing, follow-through),
    pitching (set, leg lift, stride, release, follow-through), a run, and fielding (ready, scoop, crow hop, throw).
Nothing in assets/ or the game changes: this is for the owner to approve before the game's player sheets are made.

Usage:   python3 tools/art/make_bb_sample.py
Output:  docs/art/bb_sample_v1.gif        the four moves side by side at 2x on infield dirt
         docs/art/bb_sample_v1_sheet.png  every frame at 3x with labels
         docs/art/bb_sample_v1_crew.png   Deuce, Jojo and Tank in uniform (front and side), plus in-game size
Needs:   Pillow, numpy
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel3d as P            # noqa: E402
import make_players as M       # noqa: E402
import make_anim_sample as S   # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "docs", "art")
SCALE = 1.25
FW, FH = 88, 104          # a little wider and taller than Hoops' 64 x 96: the bat sticks out
FEET_Y = 94
SHOW = 2
ANK = S.ANK

# ----------------------------------------------------------------------------- the uniform

UNIFORM = {   # the Cornfield Kings' road uniform: blue and gold, as in Hoops
    "top": "tee", "top_pal": "BLUE", "trim_pal": "GOLD",
    "shorts_pal": "GREYW", "shorts_trim": "BLUE", "shorts_len": 1.62,   # pants down over the calf
    "sock_pal": "BLUE", "sock_len": 0.5, "shoe_pal": "BLACK", "shoe_acc": "BLACK", "sole_pal": "BLACK",
    "hair": "capf", "cap_pal": "BLUE", "brim_pal": "NAVY", "sleeve": None, "tight": None, "headband": False,
}
PROP_PAL = {
    "bat": P.pal(["#f6dcae", "#dcae6c", "#a8783e", "#6a4520"]),
    "glove": P.pal(["#d8954e", "#a8642c", "#74401a", "#45240c"]),
    "glove_lace": P.pal(["#5a3416", "#3e220c", "#2c1608", "#1c0c04"]),
    "baseball": P.pal(["#ffffff", "#efece2", "#c8c2b0", "#8a8474"]),
    "bb_seam": P.pal(["#e83a3a", "#c41e2a", "#8e1220", "#5a0a14"]),
}


def load_crew():
    import json
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "crews.json")) as f:
        pals = json.load(f)["palettes"]
    out = {}
    for p in M.load_players():
        if p["id"] in ("ud_deuce", "ud_jojo", "ud_tank"):
            q = dict(p)
            for k, v in UNIFORM.items():
                q[k] = P.pal(pals[v]) if isinstance(v, str) and (k.endswith("_pal") or k in ("shorts_trim", "shoe_acc")) and False else v
            for k in ("top_pal", "trim_pal", "shorts_pal", "shorts_trim", "sock_pal", "shoe_pal", "shoe_acc",
                      "sole_pal", "cap_pal", "brim_pal"):
                q[k] = pals[UNIFORM[k]]
            if p["id"] == "ud_deuce":
                q["band_pal"] = pals["WHITE"]
            out[p["id"]] = q
    return out


# ----------------------------------------------------------------------------- props

_orig_build = P.build


def build_with_props(p, pose, expr="focus", portrait=False):
    prims, info, pp = _orig_build(p, pose, expr, portrait)
    pp = dict(pp)
    pp.update(PROP_PAL)
    props = pose.get("_props", {})
    hands = info["hands"]
    Rs = S.spine(pose)
    if props.get("bat") is not None:
        d = P.unit(*props["bat"])
        grip = (hands["L"] + hands["R"]) / 2.0
        knob = grip - d * 1.8
        tip = grip + d * 17.5
        n = 26
        for k in range(n + 1):
            t = k / n
            r = 0.42 + 0.62 * max(0.0, (t - 0.35) / 0.65) ** 0.8
            prims.append(P.Sphere(knob + (tip - knob) * t, r, "bat", "bat", t))
        prims.append(P.Sphere(knob, 0.62, "bat-1", "bat"))
    if props.get("glove"):
        gn = P.unit(*props.get("glove_n", (0.0, 0.0, 1.0)))     # the way the pocket faces (body space)
        up = P.unit(0.0, 1.0, 0.0) if abs(gn[1]) < 0.9 else P.unit(0.0, 0.0, 1.0)
        lat = np.cross(up, gn)
        lat = lat / np.linalg.norm(lat)
        upv = np.cross(gn, lat)
        R = np.stack([lat, upv, gn], 1)
        c = hands["L"] + gn * 0.9 + upv * 0.6

        def glove_mat(h, prim, c=c, R=R):
            l = R.T @ (h - c)
            if l[2] > 0.55 and abs(l[0]) < 0.45:
                return "glove_lace"
            return "glove"

        prims.append(P.Ellipsoid(c, R @ np.diag([2.0, 2.5, 1.15]), glove_mat, "glove"))
        prims.append(P.Sphere(c + upv * 2.1 + lat * 0.9, 0.75, glove_mat, "glove"))   # the fingers' tips
    where = props.get("ball")
    if where:
        bc = hands["R"] + Rs @ np.array([0.0, 0.5, 0.9]) if where == "R" else \
            hands["L"] + P.unit(*props.get("glove_n", (0, 0, 1))) * 1.6
        Rb = P.rot_z(0.6) @ P.rot_x(0.9)

        def ball_mat(h, prim, bc=bc, Rb=Rb):
            l = Rb.T @ (h - bc) / 1.25
            if abs(l[0]) < 0.16 and l[1] > -0.2:
                return "bb_seam"
            return "baseball"

        prims.append(P.Sphere(bc, 1.25, ball_mat, "baseball"))
    return prims, info, pp


P.build = build_with_props
P.SKIP_LIMB_LINE_PARTS = ("bat",)

# ----------------------------------------------------------------------------- key poses
# Body space: x = the player's left, y = up, z = facing. A right-handed batter faces the plate; the pitcher is on
# his left (+x). A pitcher faces home; his throwing hand is R (-x).


def key(py, lean, twist, fL, fR, hL, hR, bat=None, ball=None, glove=False, glove_n=(0, 0, 1), head_up=10,
        fdL=(0.15, 0, 1), fdR=(-0.15, 0, 1), poleL=(1, -0.3, -0.4), poleR=(-1, -0.3, -0.4), head_yaw=0.0):
    return dict(py=py, lean=lean, twist=twist, fL=np.array(fL, float), fR=np.array(fR, float),
                hL=np.array(hL, float), hR=np.array(hR, float), bat=None if bat is None else np.array(bat, float),
                ball=ball, glove=glove, glove_n=np.array(glove_n, float), head_up=head_up,
                fdL=np.array(fdL, float), fdR=np.array(fdR, float), poleL=poleL, poleR=poleR, head_yaw=head_yaw)


def ease(t):
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = ease(t)
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if isinstance(va, np.ndarray) and isinstance(vb, np.ndarray):
            out[k] = va + (vb - va) * t
        elif isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool):
            out[k] = va + (vb - va) * t
        else:
            out[k] = va if t < 0.5 else vb
    return out


def rig_to_pose(r, dims):
    L = dims["l1"] + dims["l2"]
    p = {"lean": r["lean"], "twist": r["twist"], "head_up": r["head_up"], "head_yaw": r["head_yaw"]}
    py = ANK + 0.9 + r["py"] * L
    S.set_legs(p, dims, py, {"L": (r["fL"], tuple(r["fdL"])), "R": (r["fR"], tuple(r["fdR"]))})
    S.set_hand(p, "L", r["hL"] + np.array([0, py, 0]), py, r["poleL"])
    S.set_hand(p, "R", r["hR"] + np.array([0, py, 0]), py, r["poleR"])
    p["_props"] = {"bat": None if r["bat"] is None else tuple(r["bat"]), "ball": r["ball"], "glove": r["glove"],
                   "glove_n": tuple(r["glove_n"])}
    return p


def batting_keys(d):
    hw = d["hw"]
    g = lambda x, y, z: [x, y, z]    # hand targets are pelvis-relative (added to the pelvis height)
    return [
        key(0.86, 12, -12, (hw + 3.0, ANK, 0.4), (-hw - 3.2, ANK, 0.0), g(-1.0, 9.6, 1.0), g(-1.6, 10.6, 0.6),
            bat=(-0.25, 0.85, -0.45), head_yaw=60, poleL=(1, -0.2, -0.6), poleR=(-1, 0.4, -0.6)),
        key(0.86, 12, -20, (hw + 3.6, ANK + 1.2, 0.2), (-hw - 3.2, ANK, 0.0), g(-2.0, 9.8, -0.4), g(-2.6, 10.8, -0.8),
            bat=(-0.05, 0.92, -0.4), head_yaw=70, poleL=(1, -0.2, -0.6), poleR=(-1, 0.4, -0.6)),
        key(0.80, 14, -14, (hw + 6.0, ANK, 0.6), (-hw - 3.2, ANK, 0.0), g(-2.0, 9.0, -0.2), g(-2.6, 10.0, -0.6),
            bat=(-0.15, 0.88, -0.5), head_yaw=65, poleL=(1, -0.2, -0.6), poleR=(-1, 0.4, -0.6)),
        key(0.79, 16, 12, (hw + 6.0, ANK, 0.6), (-hw - 3.0, ANK + 0.6, 0.2), g(-0.4, 7.4, 1.6), g(-0.9, 8.2, 1.2),
            bat=(-0.55, 0.35, -0.75), head_yaw=55, fdR=(0.2, -0.5, 1), poleL=(1, -0.6, -0.2), poleR=(-1, -0.2, -0.6)),
        key(0.79, 18, 34, (hw + 6.0, ANK, 0.6), (-hw - 2.6, ANK + 1.4, 0.6), g(1.0, 5.8, 4.0), g(0.4, 6.4, 4.0),
            bat=(0.1, 0.05, 1.0), head_yaw=40, fdR=(0.6, -0.8, 0.5), poleL=(1, -0.6, 0.2), poleR=(-1, -0.6, -0.2)),
        key(0.80, 16, 50, (hw + 6.0, ANK, 0.6), (-hw - 2.2, ANK + 1.8, 0.9), g(3.0, 6.6, 3.2), g(2.4, 7.0, 3.4),
            bat=(0.85, 0.15, 0.5), head_yaw=30, fdR=(0.7, -0.8, 0.3), poleL=(1, -0.4, 0.4), poleR=(-1, -0.6, 0.2)),
        key(0.83, 10, 60, (hw + 6.0, ANK, 0.6), (-hw - 2.0, ANK + 2.0, 1.0), g(3.0, 9.4, 0.8), g(2.4, 9.6, 1.2),
            bat=(0.55, 0.55, -0.6), head_yaw=25, fdR=(0.8, -0.8, 0.2), poleL=(1, 0.2, 0.4), poleR=(-1, -0.2, 0.6)),
        key(0.85, 6, 64, (hw + 6.0, ANK, 0.6), (-hw - 2.0, ANK + 2.0, 1.0), g(1.6, 10.6, -0.6), g(1.0, 10.8, -0.2),
            bat=(-0.35, 0.5, -0.8), head_yaw=25, fdR=(0.8, -0.8, 0.2), poleL=(1, 0.4, 0.3), poleR=(-1, 0.2, 0.6)),
    ]


def pitching_keys(d):
    hw = d["hw"]
    L = d["l1"] + d["l2"]
    return [
        key(0.92, 6, -20, (hw + 0.4, ANK, 0.4), (-hw - 0.2, ANK, -0.4), [0.4, 6.6, 3.2], [-0.6, 6.6, 3.4],
            ball="R", glove=True, glove_n=(-0.6, 0, 0.6), head_up=8),
        key(0.97, 2, -75, (hw * 0.6, ANK + 0.55 * L, 3.0), (-hw * 0.5, ANK, 0.0), [0.6, 7.2, 2.8], [-0.2, 7.2, 3.2],
            ball="R", glove=True, glove_n=(-0.6, 0, 0.6), head_up=6, fdL=(0.1, -0.6, 1), head_yaw=70),
        key(0.80, 10, -65, (hw + 0.8, ANK, 0.55 * L), (-hw * 0.6, ANK, -0.15 * L), [3.6, 8.6, 6.0], [-6.4, 8.6, -2.6],
            ball="R", glove=True, glove_n=(0.2, 0, 1), head_yaw=60, poleR=(-1, -0.8, -0.2)),
        key(0.76, 14, -40, (hw + 0.8, ANK, 0.6 * L), (-hw * 0.6, ANK + 0.6, -0.15 * L), [3.0, 8.0, 5.0], [-4.6, 13.2, -2.4],
            ball="R", glove=True, glove_n=(0.2, 0, 1), head_yaw=40, fdR=(-0.4, -0.6, 1), poleR=(-1, 1, -0.4)),
        key(0.74, 30, 26, (hw + 0.8, ANK, 0.6 * L), (-hw * 0.6, ANK + 1.6, -0.12 * L), [2.4, 6.0, 1.6], [-0.8, 11.4, 7.6],
            ball=None, glove=True, glove_n=(0.6, 0, 0.4), head_yaw=0, fdR=(0, -0.9, 0.5), poleR=(-1, 0.4, -0.6)),
        key(0.72, 44, 42, (hw + 0.8, ANK, 0.6 * L), (-hw * 0.4, ANK + 3.0, 0.0), [2.2, 4.0, 1.2], [3.2, 1.2, 5.2],
            ball=None, glove=True, glove_n=(0.6, 0, 0.4), head_yaw=0, fdR=(0, -1, 0.3), poleR=(-1, -0.4, 0.6)),
        key(0.80, 16, 0, (hw + 2.0, ANK, 0.6 * L), (-hw - 2.0, ANK, 0.55 * L), [1.6, 2.6, 5.4], [-1.6, 2.6, 5.4],
            ball=None, glove=True, glove_n=(0, 0.3, 1), head_up=14),
    ]


def fielding_keys(d):
    hw = d["hw"]
    L = d["l1"] + d["l2"]
    return [
        key(0.72, 28, 0, (hw + 2.0, ANK, 0.5), (-hw - 2.0, ANK, 0.0), [1.6, -1.6, 6.2], [-1.6, -1.4, 5.8],
            glove=True, glove_n=(0, 0.3, 1), head_up=26),
        key(0.62, 44, 0, (hw + 2.4, ANK, 1.2), (-hw - 2.2, ANK, -0.2), [1.0, -6.0, 7.6], [-0.6, -5.6, 7.2],
            glove=True, glove_n=(0, 0.6, 1), ball="G", head_up=34),
        key(0.82, 14, -10, (hw + 2.0, ANK, 0.8), (-hw - 2.0, ANK, 0.0), [0.6, 6.0, 3.4], [-0.6, 6.0, 3.4],
            glove=True, glove_n=(-0.6, 0, 0.6), ball="R", head_up=10),
        key(0.80, 12, -60, (hw + 2.0, ANK, 0.35 * L), (-hw * 0.6, ANK + 1.0, -0.1 * L), [4.0, 8.8, 4.4], [-6.0, 8.8, -2.6],
            glove=True, glove_n=(0.3, 0, 1), ball="R", head_yaw=55, poleR=(-1, -0.8, -0.2)),
        key(0.78, 14, -45, (hw + 2.0, ANK, 0.5 * L), (-hw * 0.6, ANK + 0.4, -0.12 * L), [3.6, 8.6, 5.0], [-4.4, 12.8, -2.2],
            glove=True, glove_n=(0.3, 0, 1), ball="R", head_yaw=45, poleR=(-1, 1, -0.4)),
        key(0.76, 26, 24, (hw + 2.0, ANK, 0.5 * L), (-hw * 0.6, ANK + 1.6, -0.1 * L), [2.4, 6.2, 1.6], [-0.8, 11.2, 7.4],
            glove=True, glove_n=(0.6, 0, 0.4), head_yaw=0, fdR=(0, -0.9, 0.5), poleR=(-1, 0.4, -0.6)),
        key(0.75, 36, 38, (hw + 2.0, ANK, 0.5 * L), (-hw * 0.4, ANK + 2.6, 0.1 * L), [2.0, 4.0, 1.4], [2.8, 2.0, 5.2],
            glove=True, glove_n=(0.6, 0, 0.4), head_yaw=0, fdR=(0, -1, 0.3), poleR=(-1, -0.4, 0.6)),
    ]


def sample_keys(keys, per):
    """In-betweens: `per` frames from each key to the next (the last key held one frame)."""
    out = []
    for i in range(len(keys) - 1):
        for j in range(per):
            out.append(mix(keys[i], keys[i + 1], j / per))
    out.append(keys[-1])
    return out


MOVES = [   # name, yaw (0 = facing the camera, 90 = facing right), keys function, in-betweens, ms per frame
    ("batting", 88.0, batting_keys, 2, [90, 70, 60, 55, 45, 40, 40, 40, 45, 50, 60, 70, 80, 100, 350]),
    ("pitching", 0.0, pitching_keys, 2, [200, 90, 80, 80, 70, 60, 60, 45, 45, 50, 60, 80, 400]),
    ("fielding", 40.0, fielding_keys, 2, [200, 80, 90, 120, 70, 60, 60, 55, 50, 45, 45, 60, 400]),
]


def render_frame(p, pose, yaw):
    img, cv, info = P.render(p, pose, yaw, w=FW, h=FH, ox=FW / 2.0, oy=FEET_Y, scale=SCALE)
    return img


def run_frames(p, dims, yaw, n=12):
    frames = []
    for k in range(n):
        pose, _ball = S.run_pose(k, dims, n)
        pose.pop("_root", None)
        frames.append(render_frame(p, pose, yaw))
    return frames


# ----------------------------------------------------------------------------- preview

def font(sz):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, sz)
    return ImageFont.load_default()


def dirt_bg(w, h, seed=3):
    rng = np.random.default_rng(seed)
    base = np.array([182, 132, 84], float)
    a = np.ones((h, w, 3)) * base
    a += rng.normal(0, 6, (h, w, 1))
    speck = rng.random((h, w)) < 0.03
    a[speck] -= 22
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return img


def ring(dr, cx, cy, k, col=(64, 150, 255)):
    dr.ellipse((cx - 15 * k, cy - 5 * k, cx + 15 * k, cy + 5 * k), outline=col + (230,), width=max(2, k))


def place(bg, img, cx, feet_y, k, ringcol=(64, 150, 255)):
    big = img.resize((img.width * k, img.height * k), Image.NEAREST)
    sh = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.ellipse((cx - 13 * k, feet_y - 4 * k, cx + 13 * k, feet_y + 4 * k), fill=(0, 0, 0, 70))
    ring(d, cx, feet_y, k, ringcol)
    bg.alpha_composite(sh)
    bg.alpha_composite(big, (int(cx - FW / 2 * k), int(feet_y - FEET_Y * k)))


def main():
    os.makedirs(OUT, exist_ok=True)
    crew = load_crew()
    deuce = crew["ud_deuce"]
    dims = S.body_dims(deuce)
    moves = {}
    for name, yaw, fn, per, times in MOVES:
        frames = [render_frame(deuce, rig_to_pose(r, dims), yaw) for r in sample_keys(fn(dims), per)]
        moves[name] = (frames, (times + [80] * len(frames))[:len(frames)])
    run = run_frames(deuce, dims, 135.0)
    moves["running"] = (run, [50] * len(run))
    # checks: nothing touches the frame edge
    for name, (frames, _t) in moves.items():
        for i, f in enumerate(frames):
            al = np.array(f)[:, :, 3] > 0
            if al[0].any() or al[-1].any() or al[:, 0].any() or al[:, -1].any():
                print("CHECK %s %d touches the frame edge" % (name, i))

    # animated preview: the four moves side by side, each looping on its own clock
    order = ["batting", "pitching", "fielding", "running"]
    k = SHOW
    cw, ch = FW * k + 20, FH * k + 56
    W, H = cw * len(order), ch
    total = 4000
    step = 40
    gif = []
    for t in range(0, total, step):
        bg = dirt_bg(W, H)
        dr = ImageDraw.Draw(bg)
        for c, name in enumerate(order):
            frames, times = moves[name]
            loop = sum(times)
            tt = t % loop
            acc = 0
            idx = 0
            for i, ms in enumerate(times):
                if tt < acc + ms:
                    idx = i
                    break
                acc += ms
            cx = c * cw + cw // 2
            place(bg, frames[idx], cx, 36 + FEET_Y * k, k)
            dr.text((c * cw + 10, 8), name.upper(), font=font(18), fill=(255, 250, 235))
        gif.append(bg.convert("P", palette=Image.ADAPTIVE, colors=255))
    gif[0].save(os.path.join(OUT, "bb_sample_v1.gif"), save_all=True, append_images=gif[1:], duration=step, loop=0,
                disposal=2)

    # contact sheet: every frame at 3x
    k3 = 3
    rows = [(n, moves[n][0]) for n in order]
    cols = max(len(f) for _, f in rows)
    cell_w, cell_h = FW * k3 // 2 + 6, FH * k3 // 2 + 6   # at 1.5x so the sheet stays a sensible size
    sheet = Image.new("RGBA", (150 + cols * cell_w, 40 + len(rows) * (cell_h + 10)), (26, 26, 34, 255))
    ds = ImageDraw.Draw(sheet)
    ds.text((10, 8), "Baseball style sample v1: Deuce in the Kings' road uniform (Hoops style, frames %dx%d art px)"
            % (FW, FH), font=font(16), fill=(250, 244, 230))
    for r, (name, frames) in enumerate(rows):
        y = 40 + r * (cell_h + 10)
        ds.text((10, y + 10), name, font=font(18), fill=(250, 244, 230))
        ds.text((10, y + 34), "%d frames" % len(frames), font=font(12), fill=(180, 180, 190))
        for i, f in enumerate(frames):
            x = 150 + i * cell_w
            cell = dirt_bg(cell_w - 6, cell_h - 6, seed=r * 31 + i)
            big = f.resize((cell_w - 6, cell_h - 6), Image.NEAREST)
            cell.alpha_composite(big)
            sheet.alpha_composite(cell, (x, y))
    sheet.save(os.path.join(OUT, "bb_sample_v1_sheet.png"))

    # the crew in uniform, front and side, then at the size the game shows them at the plate
    ids = ["ud_deuce", "ud_jojo", "ud_tank"]
    stand = rig_to_pose(key(0.93, 4, 0, (dims["hw"] + 0.6, ANK, 0.3), (-dims["hw"] - 0.6, ANK, -0.2),
                            [2.6, 0.6, 2.6], [-2.4, 0.4, 2.2], glove=True, glove_n=(-0.3, 0.2, 1), head_up=6), dims)
    k = 3
    cw = FW * k
    crew_img = dirt_bg(cw * 6 + 40, FH * k + 230)
    dc = ImageDraw.Draw(crew_img)
    for i, pid in enumerate(ids):
        p = crew[pid]
        dd = S.body_dims(p)
        pose = rig_to_pose(key(0.93, 4, 0, (dd["hw"] + 0.6, ANK, 0.3), (-dd["hw"] - 0.6, ANK, -0.2),
                               [2.6, 0.6, 2.6], [-2.4, 0.4, 2.2], glove=True, glove_n=(-0.3, 0.2, 1), head_up=6), dd)
        for j, yaw in enumerate((20.0, 75.0)):
            cx = 20 + (i * 2 + j) * cw + cw // 2
            place(crew_img, render_frame(p, pose, yaw), cx, 30 + FEET_Y * k, k)
        dc.text((20 + i * 2 * cw + 10, 6), p["title"], font=font(20), fill=(255, 250, 235))
    dc.text((20, FH * k + 50), "In-game size at the plate (camera zoom 1.45, drawn 1x):", font=font(16),
            fill=(255, 250, 235))
    for i, pid in enumerate(ids):
        p = crew[pid]
        dd = S.body_dims(p)
        pose = rig_to_pose(batting_keys(dd)[0], dd)
        f = render_frame(p, pose, 88.0)
        z = f.resize((int(f.width * 1.45), int(f.height * 1.45)), Image.NEAREST)
        crew_img.alpha_composite(z, (40 + i * 170, FH * k + 60))
    crew_img.save(os.path.join(OUT, "bb_sample_v1_crew.png"))
    for fn in sorted(os.listdir(OUT)):
        if fn.startswith("bb_sample_v1"):
            print("wrote docs/art/%s %d bytes" % (fn, os.path.getsize(os.path.join(OUT, fn))))


if __name__ == "__main__":
    main()
