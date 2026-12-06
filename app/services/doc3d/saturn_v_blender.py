"""Blender (bpy) 3D scenes for "El cohete que llevó al hombre a la Luna" (Saturn V).

Run with a Python that has the ``bpy`` module (Blender 4.2):
    bpyenv/bin/python saturn_v_blender.py --shot 0 --frames 0:340 --pct 67 --out DIR

Units are metres. Saturn V stack (bottom of the F-1 bells at z=0, top of the
launch-escape tower at 110.6 m), diameters 10.1 m (S-IC, S-II) and 6.6 m (S-IVB).
"""

from __future__ import annotations

import argparse
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Euler

# --------------------------------------------------------------- utilities
R1 = 5.05  # S-IC / S-II radius (10.1 m)
R3 = 3.3  # S-IVB radius (6.6 m)
HEIGHT = 110.6


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def prog(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def lerp(a, b, t):
    return a + (b - a) * t


def mat_principled(name, color, rough=0.45, metal=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    return m


def new_obj(name, mesh, mats, collection=None):
    o = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.scene.collection).objects.link(o)
    for m in mats:
        o.data.materials.append(m)
    return o


def lathe(name, prof, segs=72, mats=None, mat_fn=None, cap_top=False, cap_bottom=False, smooth_shade=True):
    """Revolve a (r, z) profile around Z. mat_fn(theta, zmid, ring_index) -> material index."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z))
                for k in range(segs)]
        rings.append(ring)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        zmid = (prof[i][1] + prof[i + 1][1]) / 2
        for k in range(segs):
            f = bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
            f.material_index = mat_fn(2 * math.pi * (k + 0.5) / segs, zmid, i) if mat_fn else 0
            f.smooth = smooth_shade
    if cap_bottom:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_fn(0, prof[0][1], 0) if mat_fn else 0
    if cap_top:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_fn(0, prof[-1][1], 0) if mat_fn else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return new_obj(name, me, mats or [])


def box(name, size, loc, mat, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = new_obj(name, me, [mat])
    o.scale = size
    o.location = loc
    o.rotation_euler = rot
    return o


def cyl(name, r, h, loc, mat, segs=24, rot=(0, 0, 0)):
    o = lathe(name, [(r, -h / 2), (r, h / 2)], segs, [mat], cap_top=True, cap_bottom=True)
    o.location = loc
    o.rotation_euler = rot
    return o


def sphere(name, r, loc, mat, segs=48, rings=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = new_obj(name, me, [mat])
    o.location = loc
    return o


def parent(children, p):
    for c in children:
        c.parent = p


def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


# ---------------------------------------------------------------- materials
class Mats:
    def __init__(self):
        self.white = mat_principled("white", (0.86, 0.86, 0.84), 0.38)
        self.black = mat_principled("black", (0.025, 0.025, 0.03), 0.5)
        self.metal = mat_principled("metal", (0.55, 0.56, 0.58), 0.3, 0.9)
        self.dark_metal = mat_principled("dark_metal", (0.08, 0.08, 0.09), 0.4, 0.8)
        self.silver = mat_principled("silver", (0.8, 0.82, 0.85), 0.18, 1.0)
        self.gold = mat_principled("gold_foil", (0.85, 0.62, 0.18), 0.25, 1.0)
        self.red = mat_principled("tower_red", (0.42, 0.06, 0.04), 0.55)
        self.concrete = mat_principled("concrete", (0.42, 0.41, 0.39), 0.85)
        self.grey = mat_principled("grey", (0.3, 0.31, 0.33), 0.6)
        self.flag = mat_principled("flag", (0.6, 0.1, 0.1), 0.5)


def bell(name, r_throat, r_exit, length, z_top, mats, segs=40):
    prof = []
    for i in range(13):
        u = i / 12
        prof.append((lerp(r_throat, r_exit, u ** 0.75), z_top - length * u))
    prof = list(reversed(prof))
    o = lathe(name, prof, segs, mats)
    o.data.materials[0].use_backface_culling = False
    return o


# --------------------------------------------------------------- Saturn V
def build_saturn(M, with_spacecraft=True):
    """Returns dict of stage empties: s1, s2, s3, sc (spacecraft stack) and the F-1 engine positions."""
    parts = {}
    root = empty("SaturnV")

    # ---- S-IC (first stage): z 5.8 -> 42.1, 5 F-1 engines below
    s1 = empty("S-IC")
    s1.parent = root

    def s1_paint(th, z, i):
        q = int(((th + math.pi / 4) % (2 * math.pi)) // (math.pi / 2))
        if 6.5 < z < 18.5:  # roll pattern: alternating black/white quadrants
            return 1 if q % 2 == 0 else 0
        if 25.5 < z < 30.5:  # intertank band
            return 1 if q % 2 == 1 else 0
        if z > 41.0:
            return 1
        return 0

    prof = [(R1, 5.8), (R1, 6.5), (R1, 12.0), (R1, 18.5), (R1, 25.5), (R1, 30.5), (R1, 36.0), (R1, 41.0), (R1, 42.1)]
    body = lathe("S-IC body", prof, 96, [M.white, M.black], s1_paint, cap_bottom=True)
    body.parent = s1
    # heat shield / thrust structure
    hs = cyl("S-IC heatshield", R1 * 0.98, 0.5, (0, 0, 5.6), M.dark_metal, 48)
    hs.parent = s1
    engines = [(0.0, 0.0)] + [(4.0 * math.cos(a), 4.0 * math.sin(a)) for a in (math.pi / 4, 3 * math.pi / 4,
                                                                                  5 * math.pi / 4, 7 * math.pi / 4)]
    parts["f1"] = engines
    for k, (x, y) in enumerate(engines):
        e = bell(f"F-1 {k}", 0.75, 1.85, 5.8, 5.8, [M.dark_metal])
        e.location = (x, y, 0)
        e.parent = s1
        # turbopump/manifold block
        b = cyl(f"F-1 pump {k}", 0.9, 1.2, (x, y, 5.9), M.metal, 16)
        b.parent = s1
        if k:
            # engine fairing (aerodynamic shroud) + fin
            a = math.atan2(y, x)
            fx, fy = math.cos(a) * 4.6, math.sin(a) * 4.6
            fr = lathe(f"fairing {k}", [(2.05, 4.3), (2.0, 7.0), (1.6, 10.5), (0.4, 13.5)], 32, [M.white])
            fr.location = (fx * 0.92, fy * 0.92, 0)
            fr.parent = s1
            # fin: trapezoid plate pointing outward
            bm = bmesh.new()
            pts = [(0.0, 4.6), (0.0, 11.0), (3.4, 8.2), (3.4, 5.2)]
            vs = [bm.verts.new((px + 5.4, -0.18, pz)) for px, pz in pts] + \
                 [bm.verts.new((px + 5.4, 0.18, pz)) for px, pz in pts]
            bm.faces.new(vs[:4][::-1])
            bm.faces.new(vs[4:])
            for i in range(4):
                bm.faces.new((vs[i], vs[(i + 1) % 4], vs[4 + (i + 1) % 4], vs[4 + i]))
            me = bpy.data.meshes.new(f"fin{k}")
            bm.to_mesh(me)
            bm.free()
            fin = new_obj(f"fin {k}", me, [M.white])
            fin.rotation_euler = (0, 0, a)
            fin.parent = s1
    # vertical "USA" lettering on the S-IC (two sides)
    for sgn in (1, -1):
        for j, ch in enumerate("USA"):
            bpy.ops.object.text_add(location=(0, 0, 0))
            tx = bpy.context.object
            tx.data.body = ch
            tx.data.size = 3.2
            tx.data.extrude = 0.02
            tx.data.align_x = "CENTER"
            tx.data.materials.append(M.black)
            tx.rotation_euler = (math.pi / 2, 0, math.pi / 2 if sgn > 0 else -math.pi / 2)
            tx.location = (sgn * (R1 + 0.03), 0, 36.5 - j * 3.6)
            tx.parent = s1
    parts["s1"] = s1

    # ---- S-II (second stage): z 42.1 -> 66.9
    s2 = empty("S-II")
    s2.parent = root

    def s2_paint(th, z, i):
        if z < 47.6:  # interstage ring (white with black band at top)
            return 1 if 46.6 < z < 47.6 else 0
        if z > 65.8:
            return 1
        return 0

    b2 = lathe("S-II body", [(R1, 42.1), (R1, 46.6), (R1, 47.6), (R1, 55.0), (R1, 65.8), (R1, 66.9)], 96,
               [M.white, M.black], s2_paint, cap_bottom=True)
    b2.parent = s2
    for k, (x, y) in enumerate([(0, 0)] + [(2.6 * math.cos(a), 2.6 * math.sin(a)) for a in (0, math.pi / 2, math.pi,
                                                                                            3 * math.pi / 2)]):
        e = bell(f"J-2 s2 {k}", 0.45, 1.0, 3.4, 46.0, [M.dark_metal], 28)
        e.location = (x, y, 0)
        e.parent = s2
    parts["s2"] = s2

    # ---- S-IVB (third stage) + adapter + Instrument Unit: z 66.9 -> 85.6
    s3 = empty("S-IVB")
    s3.parent = root

    def s3_paint(th, z, i):
        q = int(((th + math.pi / 4) % (2 * math.pi)) // (math.pi / 2))
        if 71.5 < z < 74.5:
            return 1 if q % 2 == 0 else 0
        return 0

    b3 = lathe("S-IVB body", [(R1, 66.9), (R3, 71.5), (R3, 74.5), (R3, 80.0), (R3, 84.7)], 96, [M.white, M.black],
               s3_paint, cap_bottom=True)
    b3.parent = s3
    iu = lathe("IU", [(R3, 84.7), (R3, 85.6)], 96, [M.grey])
    iu.parent = s3
    e = bell("J-2 s3", 0.45, 1.0, 3.4, 70.5, [M.dark_metal], 28)
    e.parent = s3
    parts["s3"] = s3

    if with_spacecraft:
        sc = build_apollo_stack(M, z0=85.6)
        sc.parent = root
        parts["sc"] = sc
    parts["root"] = root
    return parts


def build_apollo_stack(M, z0=85.6):
    """SLA (with LM inside) + CSM + launch escape tower, as mounted on the Saturn V."""
    sc = empty("Apollo stack", (0, 0, 0))
    sla = lathe("SLA", [(R3, z0), (1.96, z0 + 8.5)], 72, [M.white], cap_top=False)
    sla.parent = sc
    sm = lathe("SM", [(1.96, z0 + 8.5), (1.96, z0 + 12.4)], 64, [M.silver], cap_bottom=True)
    sm.parent = sc
    cm = lathe("CM+BPC", [(1.96, z0 + 12.4), (1.8, z0 + 12.6), (0.35, z0 + 15.9)], 64, [M.white])
    cm.parent = sc
    # launch-escape tower: truss + motor + nose
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        p0 = Vector((0.9 * math.cos(a), 0.9 * math.sin(a), z0 + 15.5))
        p1 = Vector((0.33 * math.cos(a), 0.33 * math.sin(a), z0 + 20.4))
        d = p1 - p0
        c = cyl(f"LES leg {k}", 0.07, d.length, (p0 + p1) / 2, M.red, 8)
        c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        c.parent = sc
    les = lathe("LES motor", [(0.33, z0 + 20.4), (0.33, z0 + 24.4), (0.2, z0 + 24.7), (0.0, z0 + 25.0)], 32,
                [M.red], cap_bottom=True)
    les.parent = sc
    return sc


def build_csm_lm(M):
    """Apollo CSM docked nose-to-nose with the LM (transposition/docking configuration). Origin at SM base."""
    root = empty("CSM_LM")
    sm = lathe("SM2", [(1.96, 0.0), (1.96, 7.5)], 64, [M.silver], cap_bottom=True, cap_top=True)
    sm.parent = root
    # SM radiator strips + RCS quads
    for k in range(4):
        a = k * math.pi / 2
        q = box(f"RCS {k}", (0.5, 0.5, 0.9), (2.05 * math.cos(a), 2.05 * math.sin(a), 6.0), M.grey)
        q.parent = root
    sps = bell("SPS", 0.5, 1.25, 2.9, 0.0, [M.dark_metal])
    sps.parent = root
    cm = lathe("CM2", [(1.96, 7.5), (1.8, 7.7), (0.42, 10.7), (0.3, 10.9)], 64, [M.silver], cap_top=True)
    cm.parent = root
    lm = build_lm(M)
    lm.parent = root
    lm.rotation_euler = (math.pi, 0, 0)
    lm.location = (0, 0, 10.9 + 6.8)
    return root


def build_lm(M, legs_deployed=True):
    """Apollo Lunar Module. Origin at the bottom of the footpads; ~7 m tall, ~9.4 m across the legs."""
    lm = empty("LM")
    # descent stage: octagonal body wrapped in gold foil
    bm = bmesh.new()
    rr = 2.1
    oct_ = [(rr * math.cos(k * math.pi / 4 + math.pi / 8), rr * math.sin(k * math.pi / 4 + math.pi / 8)) for k in range(8)]
    lo = [bm.verts.new((x, y, 1.5)) for x, y in oct_]
    hi = [bm.verts.new((x, y, 3.2)) for x, y in oct_]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for i in range(8):
        bm.faces.new((lo[i], lo[(i + 1) % 8], hi[(i + 1) % 8], hi[i]))
    me = bpy.data.meshes.new("descent")
    bm.to_mesh(me)
    bm.free()
    d = new_obj("LM descent", me, [M.gold])
    d.parent = lm
    de = bell("DPS", 0.35, 0.75, 1.5, 1.6, [M.dark_metal], 24)
    de.parent = lm
    # legs (4) with footpads
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        top = Vector((1.9 * math.cos(a), 1.9 * math.sin(a), 2.9))
        foot = Vector(((4.4 if legs_deployed else 2.4) * math.cos(a), (4.4 if legs_deployed else 2.4) * math.sin(a), 0.25))
        dv = foot - top
        c = cyl(f"leg {k}", 0.11, dv.length, (top + foot) / 2, M.silver, 10)
        c.rotation_euler = dv.to_track_quat("Z", "Y").to_euler()
        c.parent = lm
        mid = Vector((2.1 * math.cos(a), 2.1 * math.sin(a), 1.6))
        dv2 = foot - mid
        c2 = cyl(f"strut {k}", 0.06, dv2.length, (mid + foot) / 2, M.silver, 8)
        c2.rotation_euler = dv2.to_track_quat("Z", "Y").to_euler()
        c2.parent = lm
        pad = cyl(f"pad {k}", 0.45, 0.18, foot + Vector((0, 0, -0.1)), M.silver, 16)
        pad.parent = lm
    # ascent stage: angular crew cabin
    a1 = box("ascent", (3.2, 2.7, 2.1), (0, 0, 4.4), M.grey)
    a1.parent = lm
    a2 = box("ascent front", (1.2, 2.3, 1.7), (1.9, 0, 4.4), M.silver)
    a2.parent = lm
    for sy in (-1, 1):
        w = box(f"window {sy}", (0.1, 0.55, 0.5), (2.52, sy * 0.55, 4.9), M.black, (0, 0, 0))
        w.parent = lm
    tank = cyl("RCS tank", 0.55, 2.2, (-1.4, 0, 4.4), M.silver, 20, (math.pi / 2, 0, 0))
    tank.parent = lm
    hatch = cyl("docking tunnel", 0.55, 0.6, (0, 0, 5.75), M.silver, 20)
    hatch.parent = lm
    ant = cyl("antenna", 0.6, 0.06, (-0.8, 1.1, 6.3), M.silver, 20, (0.4, 0, 0))
    ant.parent = lm
    # RCS thruster quads
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        q = box(f"lm rcs {k}", (0.3, 0.3, 0.3), (1.9 * math.cos(a), 1.6 * math.sin(a), 4.9), M.dark_metal)
        q.parent = lm
    return lm


# ----------------------------------------------------------- environments
def world_sky(elev_deg=8.0, rot_deg=60.0, strength=0.6):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(elev_deg)
    sky.sun_rotation = math.radians(rot_deg)
    sky.altitude = 50
    sky.air_density = 1.0
    sky.dust_density = 1.2
    sky.ozone_density = 2.0
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return w


def world_space(star_strength=1.6):
    w = bpy.data.worlds.new("space")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 420
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.035
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(coord.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    mixn = nt.nodes.new("ShaderNodeMath")
    mixn.operation = "MULTIPLY"
    mixn.inputs[1].default_value = star_strength
    nt.links.new(ramp.outputs["Color"], mixn.inputs[0])
    nt.links.new(mixn.outputs[0], bg.inputs["Strength"])
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    return w


def sun_light(rot, energy=4.0, color=(1, 0.85, 0.7), angle=0.02):
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = angle
    o = bpy.data.objects.new("sun", ld)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = rot
    return o


def sun_toward(direction, energy=5.0, color=(1, 0.98, 0.95), angle=0.01):
    """Sun whose light travels along `direction`."""
    q = Vector(direction).normalized().to_track_quat("-Z", "Y")
    return sun_light(q.to_euler(), energy, color, angle)


def point_light(loc, energy, color, radius=1.0, kind="POINT"):
    ld = bpy.data.lights.new("pl", kind)
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ld.use_shadow = False
    o = bpy.data.objects.new("pl", ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def build_pad(M):
    """Concrete pad, Mobile Launcher deck (rocket stands on it) and red umbilical tower."""
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    nt = gm.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.004
    nz.inputs["Detail"].default_value = 8
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.05, 0.07, 0.035, 1)
    rp.color_ramp.elements[1].color = (0.2, 0.18, 0.12, 1)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], bsdf.inputs["Base Color"])
    g = lathe("ground", [(0, -0.05), (2500, -0.05)], 64, [gm])
    sea = mat_principled("sea", (0.02, 0.06, 0.09), 0.08, 0.0)
    box("ocean", (9000, 6000, 0.2), (0, 5600, 0.02), sea)
    pad = box("pad", (140, 140, 2), (0, 0, -1.0), M.concrete)
    deck_h = 7.6
    ml = box("mobile launcher", (49, 41, deck_h), (0, 8, deck_h / 2), M.grey)
    # flame-hole: dark square under the rocket
    hole = box("flame hole", (14, 14, 0.2), (0, 0, deck_h + 0.01), M.black)
    # hold-down arms (4)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        box(f"holddown {k}", (1.4, 1.4, 3.5), (6.4 * math.cos(a), 6.4 * math.sin(a), deck_h + 1.75), M.dark_metal)
    # Launch Umbilical Tower (lattice): 4 corner columns + bracing levels, beside the rocket
    tx, ty, side = 0.0, 18.0, 12.0
    H = 120.0
    cols = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cols.append(box("tower col", (0.9, 0.9, H), (tx + sx * side / 2, ty + sy * side / 2, deck_h + H / 2), M.red))
    for lvl in range(0, 41):
        z = deck_h + lvl * 3.0
        for (dx, dy, sx, sy) in ((0, -side / 2, side, 0.4), (0, side / 2, side, 0.4), (-side / 2, 0, 0.4, side),
                                 (side / 2, 0, 0.4, side)):
            box("tower beam", (sx, sy, 0.35), (tx + dx, ty + dy, z), M.red)
        if lvl % 2 == 0:  # X bracing on the rocket-facing side
            for sgn in (1, -1):
                b = box("tower brace", (0.25, 0.25, math.hypot(side, 3.0)), (tx, ty - side / 2, z + 1.5), M.red,
                        (0, sgn * math.atan2(side, 3.0), 0))
    # swing arms reaching the rocket (9 levels) + crane at top
    arms = []
    for z in (20, 34, 46, 56, 63, 74, 82, 89, 100):
        a = box("swing arm", (3.2, ty - side / 2 - R1 + 0.6, 2.2), (0, (ty - side / 2 + R1) / 2, deck_h + z - 7.6),
                M.red)
        arms.append(a)
    box("crane", (2.0, 22, 2.0), (0, ty - 4, deck_h + H + 1), M.red)
    return dict(deck_h=deck_h, arms=arms)


def build_building(M, x, y, floors=30, h_floor=3.3, w=28, d=28):
    """Generic glass office tower used only as a size reference (~100 m)."""
    H = floors * h_floor
    glass = mat_principled("glass", (0.12, 0.18, 0.24), 0.12, 0.6)
    box("building", (w, d, H), (x, y, H / 2), glass)
    for f in range(1, floors + 1):
        box("slab", (w + 0.4, d + 0.4, 0.35), (x, y, f * h_floor), mat_principled("slab", (0.7, 0.7, 0.7), 0.6))
    return H


def build_person(M, x, y, z=0.0, color=(0.9, 0.45, 0.1), height=1.8):
    """Simple human silhouette (1.8 m) for scale."""
    m = mat_principled("person", color, 0.6)
    s = height / 1.8
    for sx in (-0.12, 0.12):
        cyl("leg", 0.08 * s, 0.85 * s, (x + sx * s, y, z + 0.43 * s), m, 10)
    cyl("torso", 0.2 * s, 0.65 * s, (x, y, z + 1.18 * s), m, 12)
    sphere("head", 0.12 * s, (x, y, z + 1.65 * s), mat_principled("skin", (0.75, 0.55, 0.4), 0.5), 16, 8)


def unit_coords(nt, radius):
    """Object coordinates scaled to a unit sphere, so procedural detail is planet-sized."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = "SCALE"
    vm.inputs["Scale"].default_value = 1.0 / radius
    nt.links.new(tc.outputs["Object"], vm.inputs[0])

    class _O:
        outputs = {"Object": vm.outputs["Vector"]}
    return _O


def build_earth(radius, loc, cloud_h=None, atmo_h=None):
    """Procedural Earth: oceans, continents, clouds and an atmospheric rim."""
    m = bpy.data.materials.new("earth")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = unit_coords(nt, radius)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 6
    nz.inputs["Roughness"].default_value = 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.5, (0.01, 0.05, 0.16, 1)
    el[1].position, el[1].color = 0.53, (0.13, 0.22, 0.08, 1)
    e3 = ramp.color_ramp.elements.new(0.6)
    e3.color = (0.36, 0.3, 0.17, 1)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    sg, rg = (512, 256) if radius > 20000 else (128, 64)
    cloud_h = radius * 0.006 if cloud_h is None else cloud_h
    atmo_h = radius * 0.03 if atmo_h is None else atmo_h
    earth = sphere("Earth", radius, loc, m, sg, rg)
    # clouds
    cm = bpy.data.materials.new("clouds")
    cm.use_nodes = True
    cm.surface_render_method = "BLENDED"
    nt = cm.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
    tc = unit_coords(nt, radius)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 4.0
    nz.inputs["Detail"].default_value = 7
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.52
    rp.color_ramp.elements[1].position = 0.7
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], bsdf.inputs["Alpha"])
    clouds = sphere("Clouds", radius + cloud_h, loc, cm, sg, rg)
    # atmosphere rim (fresnel emission)
    am = bpy.data.materials.new("atmo")
    am.use_nodes = True
    am.surface_render_method = "BLENDED"
    nt = am.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.25, 0.55, 1.0, 1)
    em.inputs["Strength"].default_value = 1.6
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.5
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs[0], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    atmo = sphere("Atmosphere", radius + atmo_h, loc, am, sg, rg)
    for o in (earth, clouds, atmo):  # huge casters blow up shadow-map cost
        o.visible_shadow = False
    return earth, clouds, atmo


def build_moon(radius, loc):
    m = bpy.data.materials.new("moon")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = unit_coords(nt, radius)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 9.0
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.42
    rp.color_ramp.elements[0].color = (0.12, 0.12, 0.13, 1)
    rp.color_ramp.elements[1].position = 0.6
    rp.color_ramp.elements[1].color = (0.55, 0.54, 0.52, 1)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(vo.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.95
    return sphere("Moon", radius, loc, m, 128, 64)


def build_lunar_ground(size=400):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=size)
    g = bpy.context.object
    tex = bpy.data.textures.new("regolith", "CLOUDS")
    tex.noise_scale = 18
    d = g.modifiers.new("disp", "DISPLACE")
    d.texture = tex
    d.strength = 2.2
    # craters as subtractive rings
    rnd = random.Random(4)
    bm = bmesh.new()
    bm.from_mesh(g.data)
    craters = [(rnd.uniform(-150, 150), rnd.uniform(-60, 190), rnd.uniform(4, 26)) for _ in range(26)]
    craters.append((18.0, 20.0, 9.0))
    for v in bm.verts:
        for cx, cy, cr in craters:
            dd = math.hypot(v.co.x - cx, v.co.y - cy) / cr
            if dd < 1.3:
                v.co.z += (-0.32 * cr * (1 - dd * dd) if dd < 1 else 0.12 * cr * (1.3 - dd) / 0.3)
    bm.to_mesh(g.data)
    bm.free()
    for p in g.data.polygons:
        p.use_smooth = True
    m = mat_principled("regolith", (0.36, 0.35, 0.33), 0.97)
    g.data.materials.append(m)
    return g


# ------------------------------------------------------------- exhaust/smoke
def flame_material(name, color=(1.0, 0.55, 0.15), strength=18.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "flow"
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 6
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], fac.inputs[0])
    nt.links.new(inv.outputs[0], fac.inputs[1])
    gain = nt.nodes.new("ShaderNodeMath")
    gain.operation = "MULTIPLY"
    gain.inputs[1].default_value = 2.4
    gain.name = "gain"
    nt.links.new(fac.outputs[0], gain.inputs[0])
    cl = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(gain.outputs[0], cl.inputs["Value"])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY"
    st.inputs[1].default_value = strength
    nt.links.new(nz.outputs["Fac"], st.inputs[0])
    nt.links.new(st.outputs[0], em.inputs["Strength"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cl.outputs[0], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def smoke_material(name, color=(0.75, 0.73, 0.7), glow=(1.0, 0.5, 0.2)):
    """Billowing smoke: opacity and glow driven by the object's colour (r=opacity, g=fire glow)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_transparency_overlap = False
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*glow, 1)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(oi.outputs["Color"], sep.inputs["Color"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.5
    nz.inputs["Detail"].default_value = 5
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.6
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    a1 = nt.nodes.new("ShaderNodeMath")
    a1.operation = "MULTIPLY"
    nt.links.new(inv.outputs[0], a1.inputs[0])
    nt.links.new(nz.outputs["Fac"], a1.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = "MULTIPLY"
    nt.links.new(a1.outputs[0], a2.inputs[0])
    nt.links.new(sep.outputs["Red"], a2.inputs[1])
    a3 = nt.nodes.new("ShaderNodeMath")
    a3.operation = "MULTIPLY"
    a3.inputs[1].default_value = 2.2
    nt.links.new(a2.outputs[0], a3.inputs[0])
    cl = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(a3.outputs[0], cl.inputs["Value"])
    nt.links.new(cl.outputs[0], b.inputs["Alpha"])
    g = nt.nodes.new("ShaderNodeMath")
    g.operation = "MULTIPLY"
    g.inputs[1].default_value = 6.0
    nt.links.new(sep.outputs["Green"], g.inputs[0])
    nt.links.new(g.outputs[0], b.inputs["Emission Strength"])
    return m


class SmokePool:
    """Deterministic billowing smoke from emitters; each puff is a low-poly sphere."""

    def __init__(self, n, mat, seed=1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for f in bm.faces:
            f.smooth = True
        me = bpy.data.meshes.new("puff")
        bm.to_mesh(me)
        bm.free()
        self.objs = []
        for i in range(n):
            o = new_obj(f"puff{i}", me, [mat])
            o.hide_render = True
            o.visible_shadow = False
            self.objs.append(o)
        self.rnd = random.Random(seed)
        self.params = [(self.rnd.random(), self.rnd.random(), self.rnd.random(), self.rnd.random()) for _ in range(n)]

    def update(self, t, spawn_fn):
        """spawn_fn(i, params, t) -> None or (loc, radius, opacity, glow)."""
        for i, o in enumerate(self.objs):
            r = spawn_fn(i, self.params[i], t)
            if r is None:
                o.hide_render = True
                continue
            loc, rad, op, gl = r
            o.hide_render = False
            o.location = loc
            o.scale = (rad, rad, rad * 0.85)
            o.rotation_euler = (self.params[i][0] * 6, self.params[i][1] * 6, t * 0.1 + self.params[i][2] * 6)
            o.color = (max(0.0, min(1.0, op)), max(0.0, min(1.0, gl)), 0, 1)


# ------------------------------------------------------------------ render
def setup_render(pct, samples=8, film_exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = pct
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    sc.eevee.use_raytracing = False
    # CPU (llvmpipe) friendly shadows: per-sample shadow-map updates dominate render time
    for attr, val in (("shadow_resolution_scale", 0.35), ("shadow_ray_count", 1), ("shadow_step_count", 2),
                      ("use_shadow_jitter_viewport", False)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, val)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = film_exposure - 0.25
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    # compositor glow (bloom)
    sc.use_nodes = True
    nt = sc.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers")
    gl = nt.nodes.new("CompositorNodeGlare")
    gl.glare_type = "FOG_GLOW"
    gl.quality = "MEDIUM"
    gl.threshold = 0.9
    gl.size = 8
    gl.mix = -0.55
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    nt.links.new(gl.outputs["Image"], comp.inputs["Image"])


def camera(lens=24.0):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24.0
    cd.clip_start = 0.1
    cd.clip_end = 1e6
    o = bpy.data.objects.new("cam", cd)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def look_at(cam, target, roll=0.0):
    d = Vector(target) - cam.location
    q = d.to_track_quat("-Z", "Y")
    e = q.to_euler()
    if roll:
        e.rotate_axis("Z", roll)
    cam.rotation_euler = e


def shake(t, amp, seed=0):
    return Vector((amp * (math.sin(t * 37 + seed) * 0.6 + math.sin(t * 71 + seed * 2) * 0.4),
                   amp * (math.sin(t * 43 + seed * 3) * 0.6 + math.sin(t * 59 + seed) * 0.4),
                   amp * 0.5 * math.sin(t * 53 + seed * 5)))


# =================================================================== SHOTS
def sun_dir(elev_deg, az_deg):
    return Euler((math.radians(90 - elev_deg), 0, math.radians(az_deg)))


def dawn_env(M, elev=7.0, az=-35.0):
    world_sky(elev, az + 90 + 180, 0.55)
    sun_light(sun_dir(elev, az), 4.2, (1.0, 0.78, 0.55), 0.03)
    pad = build_pad(M)
    # floodlights on the rocket (xenon searchlights at the pad perimeter)
    for x, y in ((-60, -55), (55, -60), (-40, 70)):
        ld = bpy.data.lights.new("flood", "SPOT")
        ld.energy = 1.6e6
        ld.color = (0.85, 0.92, 1.0)
        ld.spot_size = math.radians(16)
        ld.shadow_soft_size = 2.0
        o = bpy.data.objects.new("flood", ld)
        bpy.context.scene.collection.objects.link(o)
        o.location = (x, y, 2)
        look_at(o, (0, 0, 60))
    return pad


def vapor_spawn(deck, t, n_lo=0, rate_scale=1.0):
    """LOX boil-off vapour from the S-IC and S-II vents, drifting and sinking."""
    def f(i, p, tt):
        life = 4.0
        ph = (tt / life + p[0]) % 1.0
        src = (deck + 38.5, deck + 64.0, deck + 3.0)[i % 3]
        a = p[1] * 2 * math.pi
        r0 = R1 + 0.4
        drift = 4.0 + 7.0 * ph
        x = math.cos(a) * (r0 + drift * 0.5) + 6.0 * ph
        y = math.sin(a) * (r0 + drift * 0.5) - 2.0 * ph
        z = src - 6.0 * ph ** 1.3 if i % 3 < 2 else deck + 1.5 + 2.0 * ph
        rad = 1.2 + 3.2 * ph
        op = 0.32 * math.sin(math.pi * ph) * rate_scale
        return ((x, y, z), rad, op, 0.0)
    return f


def shot_hook(M, D):
    pad = dawn_env(M)
    deck = pad["deck_h"]
    rk = build_saturn(M)
    rk["root"].location.z = deck
    vm = smoke_material("vapor", (0.92, 0.94, 0.97), (0, 0, 0))
    pool = SmokePool(90, vm, 3)
    cam = camera(18)
    vap = vapor_spawn(deck, 0)

    def update(t):
        u = smooth(prog(t, 0.0, D - 2.2))
        ang = math.radians(lerp(-62, -22, u))
        dist = lerp(24, 42, u)
        z = lerp(deck + 1.5, 118, u ** 1.15)
        back = smooth(prog(t, D - 2.6, D))
        dist += 45 * back
        z += 6 * back
        cam.location = Vector((math.cos(ang) * dist, math.sin(ang) * dist, z))
        tz = lerp(deck + 16, 104, u) + 0 * back
        look_at(cam, (0, 0, tz + lerp(8, 0, u) - 12 * back))
        cam.data.lens = lerp(16, 26, u)
        pool.update(t, vap)
    return update


def shot_compare(M, D):
    pad = dawn_env(M, elev=9.0, az=-50.0)
    deck = pad["deck_h"]
    rk = build_saturn(M)
    rk["root"].location.z = deck
    build_building(M, -95, 55)
    # two technicians on the launcher deck, beside an F-1 engine bell (3.7 m wide)
    build_person(M, 6.8, -9.0, deck)
    build_person(M, 8.0, -9.6, deck, (0.15, 0.3, 0.7), 1.72)
    vm = smoke_material("vapor", (0.92, 0.94, 0.97), (0, 0, 0))
    pool = SmokePool(60, vm, 5)
    cam = camera(24)
    vap = vapor_spawn(deck, 0, rate_scale=0.8)

    def update(t):
        u = smooth(prog(t, 0.3, D - 0.4))
        p0 = Vector((16.0, -24.0, deck + 1.7))
        p1 = Vector((150, -300, 45))
        cam.location = p0.lerp(p1, u ** 1.4)
        tgt = Vector((4.0, -4.0, deck + 3.5)).lerp(Vector((-30, 0, 58)), smooth(u ** 0.8))
        look_at(cam, tgt)
        cam.data.lens = lerp(22, 30, u)
        pool.update(t, vap)
    return update


def shot_stages(M, D):
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.008, 0.02, 1)
    sun_light(Euler((math.radians(55), 0, math.radians(-40))), 3.5, (0.9, 0.95, 1.0))
    for loc, col, e in (((-90, 60, 80), (0.3, 0.6, 1.0), 4e5), ((80, 80, 20), (1.0, 0.6, 0.3), 2e5)):
        point_light(loc, e, col, 6)
    floor = box("floor", (2000, 2000, 1), (0, 0, -30.5), mat_principled("floor", (0.01, 0.015, 0.03), 0.25, 0.6))
    rk = build_saturn(M)
    fm = flame_material("flame", (1.0, 0.55, 0.18), 14)
    fm2 = flame_material("flame_j2", (0.55, 0.65, 1.0), 10)
    flames = {}
    for key, z, pos, mat in (("s1", 0.0, rk["f1"], fm),
                             ("s2", 42.6, [(0, 0)] + [(2.6 * math.cos(a), 2.6 * math.sin(a)) for a in
                                                      (0, math.pi / 2, math.pi, 3 * math.pi / 2)], fm2),
                             ("s3", 67.1, [(0, 0)], fm2)):
        fl = []
        for (x, y) in pos:
            o = lathe("flame", [(1.6 if key == "s1" else 0.85, 0.0), (1.2, -6.0), (0.2, -18.0)], 24, [mat])
            o.location = (x, y, z)
            o.parent = rk[key]
            fl.append(o)
        flames[key] = fl
    cam = camera(32)

    def update(t):
        k = smooth(prog(t, 0.2, 1.6))
        sep1 = smooth(prog(t, 5.4, D))
        rk["s1"].location.z = -14 * k - 26 * sep1
        rk["s2"].location.z = 0
        rk["s3"].location.z = 14 * k
        rk["sc"].location.z = 26 * k
        on = {"s1": prog(t, 1.8, 2.2) * (1 - prog(t, 5.2, 5.5)), "s2": prog(t, 3.3, 3.7), "s3": prog(t, 4.6, 5.0)}
        for key, fl in flames.items():
            for o in fl:
                s = on[key]
                o.hide_render = s < 0.02
                o.scale = (1, 1, max(0.02, s * (0.9 + 0.1 * math.sin(t * 30))))
        for mt in (fm, fm2):
            mt.node_tree.nodes["flow"].inputs["Location"].default_value[2] = t * 6
        ang = math.radians(lerp(-75, -20, smooth(t / D)))
        dist = 190
        cam.location = Vector((math.cos(ang) * dist, math.sin(ang) * dist, 70 - 10 * smooth(t / D)))
        look_at(cam, (0, 0, 52 - 6 * sep1))
    return update


def exhaust_spawn(deck, rocket_z_fn, t_ign):
    """Smoke billowing out of the flame trench (both sides) and up around the pad, with fire glow."""
    def f(i, p, t):
        life = 3.2 + 2.0 * p[3]
        t0 = t_ign + p[0] * 40.0
        if t < t0 and (t - t0) > -40:
            # recycle: puffs re-emitted continuously
            pass
        age = (t - t_ign - p[0] * life) % life if t > t_ign + p[0] * life else -1
        if age < 0:
            return None
        u = age / life
        side = 1 if i % 2 else -1
        kind = i % 5
        if kind < 3:  # out of the trench, along the ground
            x = side * (14 + 120 * (1 - (1 - u) ** 2) * (0.6 + 0.6 * p[1]))
            y = (p[2] - 0.5) * 50 * u - 10
            z = 2 + 26 * u ** 1.2 * (0.5 + p[1])
            rad = 6 + 20 * u * (0.6 + p[2])
        else:  # boiling up around the base
            a = p[1] * 2 * math.pi
            x = math.cos(a) * (10 + 25 * u)
            y = math.sin(a) * (10 + 25 * u)
            z = deck + rocket_z_fn(t) * 0.3 + 4 + 30 * u
            rad = 5 + 16 * u
        op = min(1.0, age / 0.4) * (1 - u) ** 0.9 * (0.8 if kind < 3 else 0.55)
        gl = max(0.0, 0.45 - 1.6 * u) * (1.0 if kind < 3 else 0.3)
        return ((x, y, z), rad, op, gl)
    return f


def shot_ignition(M, D):
    pad = dawn_env(M, elev=6.0, az=-30.0)
    deck = pad["deck_h"]
    rk = build_saturn(M)
    root = rk["root"]
    fm = flame_material("f1flame", (1.0, 0.5, 0.15), 22)
    flames = []
    order = [0.35, 0.75, 0.75, 1.0, 1.0]  # F-1 start: centre, then opposite pairs
    for k, (x, y) in enumerate(rk["f1"]):
        o = lathe("f1 flame", [(1.85, 0.0), (2.2, -6.0), (1.6, -18.0), (0.3, -34.0)], 28, [fm])
        o.location = (x, y, 0.1)
        o.parent = rk["s1"]
        flames.append(o)
    sm = smoke_material("smoke", (0.5, 0.48, 0.45), (1.0, 0.45, 0.12))
    pool = SmokePool(170, sm, 7)
    glow = [point_light((0, 0, deck - 2), 0, (1.0, 0.55, 0.2), 8) for _ in range(2)]
    glow[1].location = (0, -26, 1.5)
    T_LIFT = 3.7
    SPLIT = 5.2

    def rz(t):  # rocket altitude above its pad position
        if t < T_LIFT:
            return 0.0
        a = t - T_LIFT
        return 0.9 * a * a + 0.3 * a
    exh = exhaust_spawn(deck, rz, 0.3)
    cam_a = camera(20)
    cam_b = camera(55)
    trail_pool = SmokePool(120, smoke_material("trail", (0.8, 0.78, 0.76), (1, 0.5, 0.2)), 9)

    def update(t):
        sc = bpy.context.scene
        if t < SPLIT:
            z = rz(t)
            sc.camera = cam_a
            base = Vector((48, -95, deck + 3.0))
            cam_a.location = base + shake(t, 0.06 + 0.35 * prog(t, 0.3, 1.5), 1)
            look_at(cam_a, (0, 0, deck + 22 + 0.6 * z + 2 * smooth(prog(t, 3.5, SPLIT))))
            cam_a.data.lens = lerp(24, 28, smooth(prog(t, 0, SPLIT)))
        else:
            u = t - SPLIT
            z = 40 + 14 * u + 5.5 * u * u
            sc.camera = cam_b
            cam_b.location = Vector((260, -520, 14)) + shake(t, 0.25, 2)
            look_at(cam_b, (0, 0, deck + z * 0.82 + 30))
            cam_b.data.lens = lerp(45, 40, prog(u, 0, D - SPLIT))
        root.location.z = deck + z
        for k, o in enumerate(flames):
            s = smooth(prog(t, order[k], order[k] + 0.5))
            o.hide_render = s < 0.02
            fl = 0.92 + 0.08 * math.sin(t * 47 + k * 2)
            o.scale = (lerp(0.6, 1.0, s), lerp(0.6, 1.0, s), max(0.02, s * fl * (1 + 0.6 * prog(t, SPLIT, D))))
        fm.node_tree.nodes["flow"].inputs["Location"].default_value[2] = t * 12
        ig = smooth(prog(t, 0.3, 1.4))
        for g in glow:
            g.data.energy = 1.5e5 * ig * (0.85 + 0.15 * math.sin(t * 33))
        glow[0].location.z = deck + z - 8
        pool.update(t, exh if t < SPLIT + 3 else (lambda i, p, tt: exh(i, p, tt)))
        # exhaust trail once the rocket has cleared the tower (wide shot)

        def trail(i, p, tt):
            if tt < SPLIT:
                return None
            u = tt - SPLIT
            emit = p[0] * (D - SPLIT)
            if emit > u:
                return None
            age = u - emit
            zz = 40 + 14 * emit + 5.5 * emit * emit
            return ((math.sin(i) * 2 * age, math.cos(i * 1.7) * 2 * age, deck + zz - 30 - 4 * age),
                    7 + 5 * age, 0.85 * max(0.0, 1 - age / 9), max(0.0, 0.6 - age))
        trail_pool.update(t, trail)
    return update


def shot_space(M, D):
    world_space()
    sun_toward((0.55, 0.7, -0.3), 5.5)
    sun_toward((-0.2, 0.97, -0.1), 1.2, (0.85, 0.9, 1.0))  # soft fill from behind the camera
    ER = 60000.0
    earth_parts = build_earth(ER, (0, 9000, -ER - 1500), 250.0, 700.0)
    for o in earth_parts:
        o.rotation_euler = (0.4, 0.0, 0.7)
    rk = build_saturn(M)
    fm = flame_material("f1v", (1.0, 0.55, 0.2), 12)
    fj = flame_material("j2v", (0.55, 0.7, 1.0), 4)
    f1 = []
    for (x, y) in rk["f1"]:
        o = lathe("vac flame", [(1.85, 0.0), (4.0, -10.0), (7.0, -36.0)], 24, [fm])
        o.location = (x, y, 0.1)
        o.parent = rk["s1"]
        f1.append(o)
    j2 = []
    for (x, y) in [(0, 0)] + [(2.6 * math.cos(a), 2.6 * math.sin(a)) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]:
        o = lathe("j2 flame", [(1.0, 0.0), (1.9, -7.0), (2.8, -22.0)], 24, [fj])
        o.location = (x, y, 42.6)
        o.parent = rk["s2"]
        j2.append(o)
    pm = smoke_material("puffs", (0.9, 0.9, 0.92), (1, 0.7, 0.4))
    pool = SmokePool(40, pm, 11)
    root = rk["root"]
    PITCH = math.radians(24)
    root.rotation_euler = (0, PITCH, 0)
    fwd0 = Vector((math.sin(PITCH), 0, math.cos(PITCH)))
    csm = build_csm_lm(M)
    moon = build_moon(1737.0, (0, 0, 0))
    moon.rotation_euler = (0.3, 0.5, 2.0)
    SPLIT = 3.7
    cam = camera(30)

    def update(t):
        sc = bpy.context.scene
        sc.camera = cam
        if t < SPLIT:
            for o in [csm, moon] + list(csm.children_recursive):
                o.hide_render = True
            for o in earth_parts:
                o.hide_render = False
            root.location = fwd0 * (60.0 * t)
            sep = prog(t, 0.6, SPLIT)
            # spent S-IC drops back and tumbles (stack-local frame)
            rk["s1"].location = Vector((0, 0, -26 * sep ** 1.4 - 5 * sep))
            rk["s1"].rotation_euler = (0.22 * sep, 0.12 * sep, 0)
            for o in f1:
                o.hide_render = t > 0.55
                o.scale = (1, 1, 0.95 + 0.05 * math.sin(t * 40))
            for o in j2:
                s_ = smooth(prog(t, 1.25, 1.9))
                o.hide_render = s_ < 0.02
                o.scale = (1, 1, max(0.02, s_ * (0.95 + 0.05 * math.sin(t * 40))))
            fm.node_tree.nodes["flow"].inputs["Location"].default_value[2] = t * 10
            fj.node_tree.nodes["flow"].inputs["Location"].default_value[2] = t * 10
            mid = root.location + fwd0 * 46
            cam.location = mid + Vector((-18 - 6 * t, -175 + 8 * t, -6))
            look_at(cam, mid + Vector((0, 0, -10 * smooth(sep))))
            cam.data.lens = 30

            def puffs(i, p, tt):  # S-IC retro-rockets and S-II ullage motors at staging
                if tt < 0.6:
                    return None
                age = tt - 0.6 - p[0] * 0.3
                if age < 0 or age > 2.2:
                    return None
                a = p[1] * 2 * math.pi
                loc = rk["s1"].matrix_world @ Vector((math.cos(a) * (R1 + 1 + 7 * age), math.sin(a) * (R1 + 1 + 7 * age),
                                                     40.0 + 3 * age))
                return (loc, 1.2 + 3 * age, 0.7 * (1 - age / 2.2), max(0.0, 0.7 - age))
            pool.update(t, puffs)
        else:
            u = t - SPLIT
            for o in [root] + list(root.children_recursive) + list(earth_parts):
                o.hide_render = True
            pool.update(t, lambda i, p, tt: None)
            for o in [csm, moon] + list(csm.children_recursive):
                o.hide_render = False
            # Apollo spacecraft (CSM docked to the LM) closing on the Moon (at the origin)
            dist = lerp(9500, 6200, smooth(u / (D - SPLIT)))
            csm.location = Vector((dist * 0.22, -dist, 700))
            d = (Vector((0, 0, 0)) - csm.location).normalized()
            csm.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            side = d.cross(Vector((0, 0, 1))).normalized()
            cam.location = csm.location - d * (38 - 2 * u) + side * 7 + Vector((0, 0, 4))
            look_at(cam, csm.location + d * 200)
            cam.data.lens = 24
    return update


def dust_spawn(lm_z_fn, t_land):
    def f(i, p, t):
        h = lm_z_fn(t)
        if h > 14:
            return None
        k = (1 - h / 14) * (1 - prog(t, t_land, t_land + 1.5))
        life = 1.4
        age = (t + p[0] * life) % life
        u = age / life
        a = p[1] * 2 * math.pi
        r = 2 + 26 * u * (0.6 + p[2])
        return ((18 + math.cos(a) * r, 20 + math.sin(a) * r, 0.4 + 1.6 * u), 1.2 + 2.6 * u, 0.6 * k * (1 - u), 0)
    return f


def shot_moon(M, D):
    world_space(1.2)
    e = math.radians(11)
    sun_toward((math.cos(math.radians(30)) * math.cos(e), math.sin(math.radians(30)) * math.cos(e), -math.sin(e)),
               6.5, (1, 0.98, 0.94), 0.005)
    build_lunar_ground()
    earth, clouds, atmo = build_earth(1200.0, (-2600, 14000, 3600))
    for o in (earth, clouds, atmo):
        o.rotation_euler = (0.3, 0.2, 1.0)
    lm = build_lm(M)
    plume = lathe("dps plume", [(0.75, 0.0), (1.1, -1.6), (1.3, -3.2)], 20, [flame_material("dps", (1.0, 0.8, 0.55), 0.9)])
    plume.parent = lm
    plume.location = (0, 0, 0.1)
    dm = smoke_material("dust", (0.45, 0.43, 0.4), (0, 0, 0))
    pool = SmokePool(70, dm, 13)
    T_LAND = 8.6

    def lm_z(t):
        u = prog(t, 0.0, T_LAND)
        return 30 * (1 - u) ** 1.6
    ds = dust_spawn(lm_z, T_LAND)
    cam = camera(28)
    gz = 1.0  # approx ground under the landing site

    def update(t):
        z = lm_z(t)
        lm.location = (18, 20, gz + z)
        lm.rotation_euler = (0.04 * math.sin(t * 1.3) * (z > 0.3), 0.03 * math.sin(t * 0.9) * (z > 0.3), 0.3)
        plume.hide_render = True  # DPS exhaust is practically invisible in vacuum
        plume.scale = (1, 1, 0.8 + 0.2 * math.sin(t * 30))
        pool.update(t, ds)
        u = smooth(t / D)
        ang = math.radians(lerp(-120, -78, u))
        dist = lerp(36, 46, u)
        cam.location = Vector((18 + math.cos(ang) * dist, 20 + math.sin(ang) * dist, lerp(4.0, 9.0, u)))
        look_at(cam, (18, 20, gz + max(4.0, z * 0.7 + 4) + 10 * smooth(prog(t, T_LAND + 1.5, D))))
        cam.data.lens = lerp(24, 22, u)
    return update


SHOTS = [shot_hook, shot_compare, shot_stages, shot_ignition, shot_space, shot_moon]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", type=int, required=True)
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--frames", type=str, default="")  # "a:b" or "a,b,c"
    ap.add_argument("--pct", type=int, default=67)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--out", type=str, required=True)
    a = ap.parse_args(argv)
    clear()
    M = Mats()
    update = SHOTS[a.shot](M, a.dur)
    setup_render(a.pct, a.samples)
    n = int(round(a.dur * a.fps))
    if ":" in a.frames:
        f0, f1 = (int(x) for x in a.frames.split(":"))
        frames = range(f0, min(f1, n))
    elif a.frames:
        frames = [int(x) for x in a.frames.split(",")]
    else:
        frames = range(n)
    os.makedirs(a.out, exist_ok=True)
    sc = bpy.context.scene
    for f in frames:
        p = os.path.join(a.out, f"{f:04d}.jpg")
        if os.path.exists(p) and not a.frames:
            continue
        update(f / a.fps)
        bpy.context.view_layer.update()
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print("FRAME", a.shot, f, flush=True)


if __name__ == "__main__":
    main()
