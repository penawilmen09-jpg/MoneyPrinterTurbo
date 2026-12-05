"""Articulated 2D characters (forward kinematics, feet pinned to the ground).

Angles are radians. Limb angle 0 points straight down; positive rotates
towards the facing direction ``f`` (+1 right, -1 left). Index 0 = far limb
(drawn first, darker), 1 = near limb.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .draw import Canvas, Cam, hexc, shade

# Proportions for a 200-unit tall figure.
THIGH, SHIN, TORSO, NECK, HEAD_R, UPPER, FORE = 47, 45, 60, 7, 16, 31, 29


@dataclass
class Look:
    name: str
    skin: tuple = hexc("c98f62")
    tunic: tuple = hexc("4f6d7a")
    trousers: tuple = hexc("3b3a36")
    sash: tuple = hexc("8a5a2b")
    hat: str = "straw"  # straw | band | topknot | helmet
    hat_color: tuple = hexc("d2b26a")
    long_coat: bool = False
    armor: bool = False
    beard: bool = False
    stripes: bool = False  # hi-vis reflective tape (modern workwear)
    scale: float = 1.0
    outline: tuple = hexc("2a1d16")


# Recurring cast (same look in every scene).
LIANG = Look("Liang", tunic=hexc("51707c"), trousers=hexc("3d3b37"), hat="straw")
WEI = Look("Wei", skin=hexc("b97e54"), tunic=hexc("8a6a43"), trousers=hexc("4a3d30"), hat="band",
           hat_color=hexc("b8473a"))
CHEN = Look("Chen", skin=hexc("d09a6c"), tunic=hexc("a98b52"), trousers=hexc("5b4a35"), hat="topknot",
            hat_color=hexc("2b2420"), beard=True)
HU = Look("Hu", skin=hexc("c08558"), tunic=hexc("6b5a7a"), trousers=hexc("36343a"), hat="straw",
          hat_color=hexc("c9a95e"))
BO = Look("Bo", skin=hexc("c4895b"), tunic=hexc("5e6b48"), trousers=hexc("3b3a30"), hat="band",
          hat_color=hexc("d9c79a"))
OPERATOR = Look("Operario", skin=hexc("c98f62"), tunic=hexc("f07a1a"), trousers=hexc("2f3f5a"), sash=hexc("2a2a2a"),
                hat="hardhat", hat_color=hexc("f4f4f0"), stripes=True)
SOLDIER = Look("Soldado", skin=hexc("c68c5f"), tunic=hexc("9e2f28"), trousers=hexc("3a2d28"),
               sash=hexc("2f2a26"), hat="helmet", hat_color=hexc("5d5f63"), long_coat=True, armor=True)
CAST = [LIANG, WEI, CHEN, HU, BO]


def _dir(a, f):
    return (f * math.sin(a), math.cos(a))


@dataclass
class Pose:
    lean: float = 0.05
    thigh: list = field(default_factory=lambda: [0.0, 0.0])
    bend: list = field(default_factory=lambda: [0.05, 0.05])
    arm: list = field(default_factory=lambda: [0.1, -0.1])
    elbow: list = field(default_factory=lambda: [0.3, 0.3])
    head: float = 0.0
    face: str = "neutral"  # neutral | strain | alert
    hand_to_brow: bool = False


def joints(x, ground_y, pose: Pose, f=1, s=1.0, lift=0.0):
    """Return world-space joint positions; the lowest foot rests on ground_y."""
    rel = {}
    feet = []
    for i in (0, 1):
        dx, dy = _dir(pose.thigh[i], f)
        knee = (dx * THIGH, dy * THIGH)
        sx, sy = _dir(pose.thigh[i] - pose.bend[i], f)
        ankle = (knee[0] + sx * SHIN, knee[1] + sy * SHIN)
        rel[f"knee{i}"], rel[f"ankle{i}"] = knee, ankle
        feet.append(ankle[1])
    hip_y = ground_y - (max(feet) + 6) * s - lift
    hip = (x, hip_y)

    def w(p):
        return (hip[0] + p[0] * s, hip[1] + p[1] * s)

    J = {"hip": hip}
    for i in (0, 1):
        J[f"knee{i}"] = w(rel[f"knee{i}"])
        J[f"ankle{i}"] = w(rel[f"ankle{i}"])
    ux, uy = f * math.sin(pose.lean), -math.cos(pose.lean)
    J["shoulder"] = (hip[0] + ux * TORSO * s, hip[1] + uy * TORSO * s)
    J["neck"] = (J["shoulder"][0] + ux * NECK * s, J["shoulder"][1] + uy * NECK * s)
    hl = pose.lean + pose.head
    J["head"] = (J["neck"][0] + f * math.sin(hl) * HEAD_R * s, J["neck"][1] - math.cos(hl) * HEAD_R * s)
    for i in (0, 1):
        a = pose.arm[i] + pose.lean * 0.5
        dx, dy = _dir(a, f)
        el = (J["shoulder"][0] + dx * UPPER * s, J["shoulder"][1] + dy * UPPER * s)
        dx2, dy2 = _dir(a + pose.elbow[i], f)
        J[f"elbow{i}"] = el
        J[f"hand{i}"] = (el[0] + dx2 * FORE * s, el[1] + dy2 * FORE * s)
    J["f"], J["s"], J["lean"] = f, s, pose.lean
    return J


def _leg(cv, cam, J, i, look, k):
    col = shade(look.trousers, k)
    ol = look.outline
    z = cam.z * J["s"]
    hip, knee, ankle = cam.p(*J["hip"]), cam.p(*J[f"knee{i}"]), cam.p(*J[f"ankle{i}"])
    cv.limb(hip, knee, 17 * z, col, ol, 2.2 * z)
    cv.limb(knee, ankle, 14 * z, col, ol, 2.2 * z)
    # straw sandal / foot
    f = J["f"]
    foot_end = cam.p(J[f"ankle{i}"][0] + f * 16 * J["s"], J[f"ankle{i}"][1] + 2 * J["s"])
    cv.limb(ankle, foot_end, 8 * z, shade(look.skin, 0.85 * k), ol, 1.8 * z)


def _arm(cv, cam, J, i, look, k):
    z = cam.z * J["s"]
    ol = look.outline
    sh, el, ha = cam.p(*J["shoulder"]), cam.p(*J[f"elbow{i}"]), cam.p(*J[f"hand{i}"])
    cv.limb(sh, el, 14 * z, shade(look.tunic, k), ol, 2.2 * z)
    cv.limb(el, ha, 11 * z, shade(look.skin, k), ol, 2.0 * z)
    cv.circle(ha[0], ha[1], 6.5 * z, shade(look.skin, k), ol, 1.6 * z)


def _torso(cv, cam, J, look):
    f, s, lean = J["f"], J["s"], J["lean"]
    z = cam.z * s
    ux, uy = f * math.sin(lean), -math.cos(lean)
    px, py = -uy * f, ux * f  # perpendicular (towards facing)
    hip, sh = J["hip"], J["shoulder"]
    hem = 48 if look.long_coat else 30
    bw, tw = 21 * s, 17 * s

    def P(base, along, side):
        return cam.p(base[0] + ux * along * s + px * side * f, base[1] + uy * along * s + py * side * f)

    body = [P(sh, 2, -tw), P(sh, 2, tw), P(hip, -hem, bw + 4 * s), P(hip, -hem, -bw - 2 * s)]
    cv.poly(body, look.tunic)
    cv.line(body + [body[0]], look.outline, 2.4 * z)
    # tunic fold + sash
    cv.line([P(sh, -6, 2), P(hip, -hem + 4, 6)], shade(look.tunic, 0.78), 2.2 * z)
    a, b = P(hip, 4, -bw), P(hip, 4, bw)
    cv.line([a, b], look.sash, 8 * z)
    if look.stripes:
        for al in (40, 18):
            q0, q1 = P(hip, al, -bw + 1), P(hip, al, bw - 1)
            cv.line([q0, q1], hexc("e8eef2"), 4.5 * z)
    if look.armor:
        for r in range(4):
            al = 50 - r * 13
            for c in range(-1, 2):
                q = P(hip, al, c * 9 * s / max(s, 1e-6))
                cv.rect(q[0] - 3.5 * z, q[1] - 3 * z, q[0] + 3.5 * z, q[1] + 3 * z, hexc("c9a64a"))


def _head(cv, cam, J, look, pose: Pose, t=0.0):
    f, s = J["f"], J["s"]
    z = cam.z * s
    hx, hy = cam.p(*J["head"])
    nx, ny = cam.p(*J["neck"])
    cv.limb((nx, ny), (hx, hy), 10 * z, look.skin, look.outline, 2 * z)
    r = HEAD_R * z
    cv.circle(hx, hy, r, look.skin, look.outline, 2.2 * z)
    # nose
    cv.poly([(hx + f * r * 0.85, hy - r * 0.15), (hx + f * r * 1.22, hy + r * 0.22), (hx + f * r * 0.85, hy + r * 0.3)],
            shade(look.skin, 0.92))
    # ear
    cv.ellipse(hx - f * r * 0.2, hy + r * 0.05, r * 0.2, r * 0.28, shade(look.skin, 0.85))
    ex, ey = hx + f * r * 0.48, hy - r * 0.12
    dark = hexc("1d1410")
    if pose.face == "strain":
        cv.line([(ex - f * r * 0.22, ey), (ex + f * r * 0.18, ey + r * 0.04)], dark, 2.6 * z)
        cv.line([(ex - f * r * 0.3, ey - r * 0.34), (ex + f * r * 0.25, ey - r * 0.2)], dark, 3.0 * z)
        cv.line([(hx + f * r * 0.3, hy + r * 0.52), (hx + f * r * 0.75, hy + r * 0.48)], dark, 2.4 * z)
        # sweat drop
        sd = (t * 1.7) % 1.0
        dx, dy = hx - f * r * 0.05, hy - r * 0.55 + sd * r * 1.2
        cv.ellipse(dx, dy, r * 0.11, r * 0.17, hexc("bfe3f2"))
    else:
        cv.circle(ex, ey, r * 0.12, dark)
        brow_k = -0.36 if pose.face == "alert" else -0.3
        cv.line([(ex - f * r * 0.22, ey + r * brow_k), (ex + f * r * 0.2, ey + r * (brow_k - 0.04))], dark, 2.4 * z)
        cv.line([(hx + f * r * 0.35, hy + r * 0.5), (hx + f * r * 0.68, hy + r * 0.46)], shade(look.skin, 0.6), 2 * z)
    if look.beard:
        cv.poly([(hx + f * r * 0.2, hy + r * 0.55), (hx + f * r * 0.8, hy + r * 0.45), (hx + f * r * 0.45, hy + r * 1.25)],
                hexc("3a302a"))
    # hair / hat
    if look.hat == "straw":
        brim = [(hx - r * 2.2, hy - r * 0.35), (hx + r * 2.2, hy - r * 0.35), (hx, hy - r * 1.75)]
        cv.poly(brim, look.hat_color)
        cv.line(brim + [brim[0]], look.outline, 2.2 * z)
        for k in (-1.2, -0.45, 0.35, 1.1):
            cv.line([(hx + r * k * 1.0, hy - r * 0.4), (hx, hy - r * 1.6)], shade(look.hat_color, 0.82), 1.4 * z)
        cv.line([(hx - f * r * 0.3, hy - r * 0.3), (hx + f * r * 0.1, hy + r * 0.85)], hexc("6b5232"), 1.2 * z)
    elif look.hat == "band":
        cv.poly([(hx - r * 1.02, hy - r * 0.15), (hx - r * 0.95, hy - r * 0.75), (hx, hy - r * 1.05),
                 (hx + r * 0.95, hy - r * 0.75), (hx + r * 1.02, hy - r * 0.15)], hexc("231a15"))
        cv.line([(hx - r * 1.0, hy - r * 0.42), (hx + r * 1.0, hy - r * 0.42)], look.hat_color, 5 * z)
        tail = (hx - f * r * 1.0, hy - r * 0.42)
        cv.line([tail, (tail[0] - f * r * 0.7, tail[1] + r * 0.5 + math.sin(t * 6) * r * 0.1)], look.hat_color, 3.5 * z)
    elif look.hat == "topknot":
        cv.poly([(hx - r * 1.02, hy - r * 0.05), (hx - r * 0.9, hy - r * 0.8), (hx, hy - r * 1.06),
                 (hx + r * 0.9, hy - r * 0.8), (hx + r * 0.7, hy - r * 0.35)], look.hat_color)
        cv.circle(hx - f * r * 0.15, hy - r * 1.2, r * 0.38, look.hat_color)
        cv.line([(hx - f * r * 0.5, hy - r * 1.22), (hx + f * r * 0.2, hy - r * 1.22)], hexc("caa15a"), 2 * z)
    elif look.hat == "hardhat":
        dome = []
        for k in range(11):
            a = math.pi + k / 10 * math.pi
            dome.append((hx + math.cos(a) * r * 1.08, hy - r * 0.25 + math.sin(a) * r * 1.05))
        cv.poly(dome, look.hat_color)
        cv.line(dome + [dome[0]], look.outline, 2 * z)
        cv.line([(hx - f * r * 0.9, hy - r * 0.22), (hx + f * r * 1.55, hy - r * 0.22)], shade(look.hat_color, 0.85), 4 * z)
        cv.line([(hx - r * 0.1, hy - r * 1.25), (hx - r * 0.1, hy - r * 0.35)], shade(look.hat_color, 0.9), 2.4 * z)
    elif look.hat == "helmet":
        dome = [(hx - r * 1.12, hy - r * 0.2)]
        for k in range(9):
            a = math.pi + k / 8 * math.pi
            dome.append((hx + math.cos(a) * r * 1.12, hy - r * 0.2 + math.sin(a) * r * 1.15))
        cv.poly(dome, look.hat_color)
        cv.line(dome + [dome[0]], look.outline, 2.2 * z)
        cv.line([(hx - r * 1.35, hy - r * 0.15), (hx + r * 1.35, hy - r * 0.15)], shade(look.hat_color, 0.7), 5 * z)
        cv.line([(hx, hy - r * 1.3), (hx, hy - r * 1.9)], hexc("c9a64a"), 3 * z)
        tas = (hx - f * r * 0.2 + math.sin(t * 5) * r * 0.1, hy - r * 1.75)
        cv.poly([(hx, hy - r * 1.85), (tas[0] - f * r * 0.7, tas[1] + r * 0.6), (tas[0] - f * r * 0.1, tas[1] + r * 0.75)],
                hexc("c8302a"))
    if pose.hand_to_brow:
        pass


def draw_person(cv: Canvas, cam: Cam, J, look: Look, pose: Pose, t=0.0, behind=None, middle=None, front=None):
    _arm(cv, cam, J, 0, look, 0.72)
    _leg(cv, cam, J, 0, look, 0.72)
    if behind:
        behind(J)
    _leg(cv, cam, J, 1, look, 1.0)
    _torso(cv, cam, J, look)
    if middle:
        middle(J)
    _head(cv, cam, J, look, pose, t)
    _arm(cv, cam, J, 1, look, 1.0)
    if front:
        front(J)


# ------------------------------------------------------------- pose library
def walk_pose(ph, load=0.0):
    sp = math.sin(ph)
    amp = 0.42 - 0.1 * load
    p = Pose(lean=0.06 + 0.22 * load)
    p.thigh = [-amp * sp, amp * sp]
    p.bend = [0.08 + 0.75 * max(0.0, -math.cos(ph)), 0.08 + 0.75 * max(0.0, math.cos(ph))]
    p.arm = [0.38 * sp, -0.38 * sp]
    p.elbow = [0.35, 0.35]
    p.face = "strain" if load > 0.5 else "neutral"
    return p


def walk_lift(ph):
    return abs(math.cos(ph)) * 3.0


def dig_pose(ph):
    """Pick/hoe swing: slow raise, fast strike. Returns (pose, swing 0..1, strike flag phase)."""
    c = ph % 1.0
    if c < 0.62:
        k = math.sin(c / 0.62 * math.pi / 2)
        sw = k
    else:
        sw = 1 - ((c - 0.62) / 0.38) ** 0.5
    up = -0.2 + 3.1 * sw  # arm angle: down-forward -> overhead behind
    p = Pose(lean=0.45 - 0.35 * sw)
    p.thigh = [-0.35, 0.5]
    p.bend = [0.1, 0.65]
    p.arm = [up, up - 0.05]
    p.elbow = [0.25, 0.2]
    p.face = "strain"
    return p, sw


def ram_pose(ph):
    """Lift the rammer and drop it. ph cycles 0..1; impact at c==0."""
    c = ph % 1.0
    lift = math.sin(c * math.pi) ** 0.8 if c < 0.75 else 0.0
    if c >= 0.75:
        lift = 0.0
    p = Pose(lean=0.08)
    knee = 0.45 * (1 - lift)
    p.thigh = [-0.1 + knee * 0.5, 0.25 + knee * 0.6]
    p.bend = [knee * 1.1, knee * 1.3]
    p.arm = [1.0 + 1.25 * lift, 0.85 + 1.25 * lift]
    p.elbow = [1.2 - 0.6 * lift, 1.25 - 0.6 * lift]
    p.face = "strain"
    return p, lift


def stand_pose(face="neutral", arms=(0.12, -0.08)):
    p = Pose(lean=0.02, face=face)
    p.thigh = [-0.06, 0.08]
    p.bend = [0.04, 0.04]
    p.arm = list(arms)
    return p


# ------------------------------------------------------------------- props
def draw_shoulder_pole(cv, cam, J, ph, length=170, load_col=hexc("9b7249")):
    f, s = J["f"], J["s"]
    z = cam.z * s
    sh = J["shoulder"]
    cx, cy = sh[0] + f * 2 * s, sh[1] - 6 * s
    bounce = math.sin(ph * 2) * 7 * s
    ends = [(cx - f * length / 2 * s, cy + bounce), (cx + f * length / 2 * s, cy + bounce)]
    pts = [cam.p(*ends[0]), cam.p(cx, cy), cam.p(*ends[1])]
    cv.line(pts, hexc("2a1d16"), 9 * z)
    cv.line(pts, hexc("a87e45"), 5.5 * z)
    for ex, ey in ends:
        sway = math.sin(ph * 2 + 0.6) * 4 * s
        bx, by = ex + sway, ey + 52 * s
        cv.line([cam.p(ex, ey), cam.p(bx - 15 * s, by)], hexc("5a4630"), 1.6 * z)
        cv.line([cam.p(ex, ey), cam.p(bx + 15 * s, by)], hexc("5a4630"), 1.6 * z)
        basket = [cam.p(bx - 22 * s, by), cam.p(bx + 22 * s, by), cam.p(bx + 16 * s, by + 32 * s), cam.p(bx - 16 * s, by + 32 * s)]
        mound = [cam.p(bx - 21 * s, by + 1), cam.p(bx - 8 * s, by - 12 * s), cam.p(bx + 9 * s, by - 10 * s), cam.p(bx + 21 * s, by + 1)]
        cv.poly(mound, load_col)
        cv.poly(basket, hexc("b48a4a"))
        cv.line(basket + [basket[0]], hexc("2a1d16"), 2.2 * z)
        for k in range(1, 4):
            yy = by + k * 8 * s
            cv.line([cam.p(bx - 21 * s + k * 1.6 * s, yy), cam.p(bx + 21 * s - k * 1.6 * s, yy)], hexc("8b6534"), 1.4 * z)


def draw_wheelbarrow(cv, cam, x, gy, f, wheel_angle, s=1.0, load=True):
    """Single-wheel Chinese wheelbarrow (Han-era design), wheel in front."""
    z = cam.z * s
    wr = 30 * s
    wx, wy = x + f * 70 * s, gy - wr
    hx, hy = x - f * 70 * s, gy - 70 * s
    ol = hexc("2a1d16")
    wood = hexc("8a5d33")
    # handles/frame
    cv.line([cam.p(hx, hy), cam.p(wx, wy - 8 * s)], ol, 11 * z)
    cv.line([cam.p(hx, hy), cam.p(wx, wy - 8 * s)], wood, 7 * z)
    cv.line([cam.p(x - f * 20 * s, gy - 52 * s), cam.p(x - f * 25 * s, gy - 4 * s)], ol, 7 * z)
    # tray + stones
    tray = [cam.p(x - f * 35 * s, gy - 62 * s), cam.p(x + f * 55 * s, gy - 48 * s), cam.p(x + f * 50 * s, gy - 36 * s),
            cam.p(x - f * 32 * s, gy - 48 * s)]
    if load:
        for k in range(5):
            sx = x + f * (-22 + k * 17) * s
            sy = gy - (64 - k * 2.5) * s
            r = (11 + (k % 2) * 4) * s
            st = [cam.p(sx - r, sy + r * 0.4), cam.p(sx - r * 0.5, sy - r * 0.6), cam.p(sx + r * 0.6, sy - r * 0.5),
                  cam.p(sx + r, sy + r * 0.4)]
            cv.poly(st, shade(hexc("8f8a80"), 0.85 + 0.08 * (k % 3)))
            cv.line(st + [st[0]], ol, 1.8 * z)
    cv.poly(tray, hexc("a06c3c"))
    cv.line(tray + [tray[0]], ol, 2.2 * z)
    # wheel
    c = cam.p(wx, wy)
    cv.circle(c[0], c[1], wr * cam.z, hexc("6b4423"), ol, 3 * z)
    cv.circle(c[0], c[1], wr * cam.z * 0.78, hexc("9a6a3c"))
    for k in range(6):
        a = wheel_angle + k * math.pi / 3
        cv.line([c, (c[0] + math.cos(a) * wr * cam.z * 0.78, c[1] + math.sin(a) * wr * cam.z * 0.78)], hexc("4a2f18"), 3 * z)
    cv.circle(c[0], c[1], 5 * z, ol)
    return (hx, hy)


def draw_pick(cv, cam, J, swing, f):
    """Pick held in both hands; head at the far end of the handle."""
    s = J["s"]
    z = cam.z * s
    h = J["hand1"]
    e = J["elbow1"]
    dx, dy = h[0] - e[0], h[1] - e[1]
    n = math.hypot(dx, dy) or 1
    dx, dy = dx / n, dy / n
    tip = (h[0] + dx * 62 * s, h[1] + dy * 62 * s)
    a, b = cam.p(*h), cam.p(*tip)
    cv.line([a, b], hexc("2a1d16"), 8 * z)
    cv.line([a, b], hexc("a97b45"), 5 * z)
    px, py = -dy, dx
    head = [cam.p(tip[0] + px * 24 * s, tip[1] + py * 24 * s), cam.p(tip[0] - px * 18 * s, tip[1] - py * 18 * s)]
    cv.line(head, hexc("2a1d16"), 9 * z)
    cv.line(head, hexc("7c7f84"), 5.5 * z)
    return tip


def draw_rammer(cv, cam, J, lift, ground_y):
    """Heavy wooden rammer held vertically in front of the worker."""
    s = J["s"]
    z = cam.z * s
    hx = (J["hand0"][0] + J["hand1"][0]) / 2
    top_y = min(J["hand0"][1], J["hand1"][1]) - 30 * s
    foot_y = ground_y - lift * 60 * s
    head_h = 26 * s
    a, b = cam.p(hx, top_y), cam.p(hx, foot_y - head_h)
    cv.line([a, b], hexc("2a1d16"), 9 * z)
    cv.line([a, b], hexc("b08550"), 5.5 * z)
    blk = [cam.p(hx - 13 * s, foot_y - head_h), cam.p(hx + 13 * s, foot_y - head_h), cam.p(hx + 15 * s, foot_y),
           cam.p(hx - 15 * s, foot_y)]
    cv.poly(blk, hexc("7a5530"))
    cv.line(blk + [blk[0]], hexc("2a1d16"), 2.2 * z)
    return (hx, foot_y)


def draw_spear(cv, cam, J, s=1.0, upright=True):
    z = cam.z * s
    h = J["hand0"]
    base = (h[0], h[1] + 70 * s)
    tip = (h[0] + 6 * s, h[1] - 150 * s)
    cv.line([cam.p(*base), cam.p(*tip)], hexc("2a1d16"), 7 * z)
    cv.line([cam.p(*base), cam.p(*tip)], hexc("7d5631"), 4 * z)
    blade = [cam.p(tip[0] - 6 * s, tip[1]), cam.p(tip[0] + 1 * s, tip[1] - 30 * s), cam.p(tip[0] + 8 * s, tip[1])]
    cv.poly(blade, hexc("c7ccd2"), hexc("2a1d16"), 1.6 * z)
    cv.poly([cam.p(tip[0] - 5 * s, tip[1] + 2 * s), cam.p(tip[0] + 7 * s, tip[1] + 2 * s), cam.p(tip[0] + 1 * s, tip[1] + 16 * s)],
            hexc("c8302a"))
