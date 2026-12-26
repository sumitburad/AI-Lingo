"""Render a Reel's pictures in real 3D with Blender (the bpy module), as clay models on a clay set.

Run with a Python that has bpy installed: `python render3d.py plan.json out_dir`. The plan, written by scene3d.py,
lists each scene's set and every stop-motion pose to render, as the shapes the illustrations drew. Each flat shape
becomes a clay model with real thickness: polygons and cards become slabs, filled ovals become pebbles, lines become
rolled coils, words become raised letters. Later shapes sit on the earlier ones they overlap, like clay pressed on
clay. The robot is a full 3D character, and the RAG explainer is staged in a 3D library. Cycles renders on the CPU
with a denoiser, so no graphics card is needed. Free software only; nothing is sent anywhere."""

import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

S = 240.  # Pixels of the 720 x 1280 layout per Blender unit.
FLOOR = 832.  # The layout's floor line: things drawn standing on it stand on the table.
CX = 360.
PINK, PINK_DEEP, BLUSH = '#f39cb0', '#d4708a', '#f07f9b'
TEAL, TEAL_LIGHT = '#2fb3ab', '#86dcd3'
EYE, PUPIL, MOUTH = '#fbf8f0', '#1d2327', '#7d2c43'
SPARK, QUESTION, ORANGE = '#ffd23f', '#ff8a3d', '#ff8c4b'
WOOD_LIGHT, WOOD, WOOD_DARK = '#cf935f', '#b37548', '#875335'
BOOKS = ('#b8a4e3', '#8fd3b9', '#5cbcb3', '#f2cf72', '#f4a685', '#ea98ad', '#9ac6ee', '#d6b48a')
FONT_DIR = Path(__file__).with_name('assets') / 'fonts'
DARK = '#18282b'
DARK_CLAY = '#2f3b3e'


def lin(colour):
    h = colour.lstrip('#')
    if len(h) == 3: h = ''.join(c*2 for c in h)
    c = [int(h[i:i + 2], 16)/255 for i in (0, 2, 4)]
    return tuple((v/12.92 if v <= .04045 else ((v + .055)/1.055)**2.4) for v in c) + (1.,)


def smooth(x):
    x = min(1., max(0., x))
    return x*x*(3 - 2*x)


def ramp(u, a, b):
    return smooth((u - a)/(b - a))


def ease(x):
    x = min(1., max(0., x)) - 1
    return 1 + 2.7*x**3 + 1.7*x**2


# Materials: plasticine with lumps, grain and thumbprints in its surface.

_mats = {}


def clay(colour, rough=.72, bump=.32, emit=0., gloss=.35):
    colour = DARK_CLAY if colour.lower() == DARK else colour
    key = (colour.lower(), rough, bump, emit, gloss)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('clay ' + colour)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(colour)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = gloss
    if emit:
        b.inputs['Emission Color'].default_value = lin(colour)
        b.inputs['Emission Strength'].default_value = emit
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        lumps = nt.nodes.new('ShaderNodeTexNoise')
        lumps.inputs['Scale'].default_value = 7; lumps.inputs['Detail'].default_value = 4
        lumps.inputs['Roughness'].default_value = .55
        grain = nt.nodes.new('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value = 140; grain.inputs['Detail'].default_value = 1
        prints = nt.nodes.new('ShaderNodeTexWave')
        prints.wave_type = 'RINGS'; prints.inputs['Scale'].default_value = 16
        prints.inputs['Distortion'].default_value = 9; prints.inputs['Detail'].default_value = 1
        for t in (lumps, grain, prints): nt.links.new(tc.outputs['Object'], t.inputs['Vector'])
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .25
        nt.links.new(grain.outputs['Fac'], a.inputs[0]); nt.links.new(lumps.outputs['Fac'], a.inputs[2])
        c = nt.nodes.new('ShaderNodeMath'); c.operation = 'MULTIPLY_ADD'; c.inputs[1].default_value = .12
        nt.links.new(prints.outputs['Fac'], c.inputs[0]); nt.links.new(a.outputs[0], c.inputs[2])
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = bump; bn.inputs['Distance'].default_value = .03
        nt.links.new(c.outputs[0], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    _mats[key] = m
    return m


# Building blocks. Every object goes into one collection, so a scene or a pose can be cleared at once.

class Shop:
    def __init__(self, name):
        self.coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.coll)
        self.n = 0

    def link(self, o, colour, **mat):
        self.coll.objects.link(o)
        if colour is not None:
            if o.data is SPHERE[0]:
                o.material_slots[0].link = 'OBJECT'
                o.material_slots[0].material = clay(colour, **mat)
            else:
                o.data.materials.append(clay(colour, **mat))
        self.n += 1
        return o

    def clear(self):
        for o in list(self.coll.objects):
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data is not None and data.users == 0 and not data.use_fake_user:
                if isinstance(data, bpy.types.Mesh): bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Curve): bpy.data.curves.remove(data)

    def mesh(self, name, verts, faces, colour, bevel=0., segments=3, subsurf=0, **mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        if bevel > 0:
            m = o.modifiers.new('bevel', 'BEVEL')
            m.width, m.segments, m.limit_method, m.angle_limit = bevel, segments, 'ANGLE', math.radians(35)
            m.harden_normals = True
        if subsurf:
            s = o.modifiers.new('sub', 'SUBSURF'); s.levels = 0; s.render_levels = subsurf
        return self.link(o, colour, **mat)

    def box(self, name, centre, size, colour, radius=.05, rot=(0, 0, 0), **mat):
        """A rounded box of clay."""
        sx, sy, sz = (max(1e-3, v)/2 for v in size)
        v = [(x*sx, y*sy, z*sz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(v, [], f); me.update()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        o.location, o.rotation_euler = centre, rot
        r = min(radius, min(sx, sy, sz)*.98)
        if r > 1e-3:
            m = o.modifiers.new('bevel', 'BEVEL'); m.width, m.segments = r, 5
        s = o.modifiers.new('sub', 'SUBSURF'); s.levels = 0; s.render_levels = 1
        return self.link(o, colour, **mat)

    def ball(self, name, centre, radii, colour, rot=(0, 0, 0), **mat):
        o = bpy.data.objects.new(name, SPHERE[0])
        o.location, o.scale, o.rotation_euler = centre, radii, rot
        return self.link(o, colour, **mat)

    def coil(self, name, pts, r, colour, caps=True, cyclic=False, **mat):
        """A rolled coil of clay along points, with rounded ends."""
        pts = dedupe(pts, 1e-4)
        if len(pts) < 2: return None
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, c in zip(sp.points, pts): p.co = (c[0], c[1], c[2], 1)
        sp.use_cyclic_u = cyclic
        o = self.link(bpy.data.objects.new(name, cu), colour, **mat)
        if caps and not cyclic:
            for end in (pts[0], pts[-1]): self.ball(name + ' end', end, (r, r, r), colour, **mat)
        return o

    def text(self, name, body, centre, size, colour, depth, font=None, align=('CENTER', 'CENTER'), rot=None, **mat):
        cu = bpy.data.curves.new(name, 'FONT')
        cu.body = body; cu.size = size; cu.extrude = depth/2; cu.bevel_depth = min(depth*.3, size*.03)
        cu.bevel_resolution = 2
        try: cu.font = bpy.data.fonts.load(str(font or FONT_DIR/'Montserrat-ExtraBold.ttf'), check_existing=True)
        except (RuntimeError, OSError): pass
        cu.align_x, cu.align_y = align
        o = bpy.data.objects.new(name, cu)
        o.location = centre
        o.rotation_euler = rot or (math.pi/2, 0, 0)
        return self.link(o, colour, **mat)


SPHERE = []


def unit_sphere():
    if not SPHERE:
        import bmesh
        me = bpy.data.meshes.new('unit sphere')
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=1.)
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        me.materials.append(None)
        me.use_fake_user = True
        SPHERE.append(me)
    return SPHERE[0]


def dedupe(pts, eps):
    out = []
    for p in pts:
        if not out or (Vector(p) - Vector(out[-1])).length > eps: out.append(tuple(p))
    return out


def world(x, y, depth=0.):
    """A layout point (pixels, y down) on the picture plane, `depth` units towards the camera."""
    return ((x - CX)/S, -depth, (FLOOR - y)/S)


# The robot: pink clay with teal ears, antenna and chest panel, googly eyes.

ARMS = {
    'rest': ([(-36, 22), (-50, 40), (-48, 58)], [(36, 22), (50, 40), (48, 58)]),
    'chin': ([(-36, 22), (-50, 40), (-48, 58)], [(34, 24), (46, 44), (16, 18)]),
    'reach': ([(-34, 20), (-64, -8), (-84, -54)], [(36, 22), (50, 40), (48, 58)]),
    'write': ([(-36, 22), (-50, 40), (-48, 58)], [(34, 24), (54, 50), (34, 70)]),
    'hold': ([(-34, 24), (-48, 48), (-26, 60)], [(34, 24), (48, 48), (26, 60)]),
    'cheer': ([(-34, 20), (-62, -6), (-70, -46)], [(34, 20), (62, -6), (70, -46)]),
    'grab': ([(-34, 20), (-62, 12), (-90, 4)], [(36, 22), (50, 40), (48, 58)]),
    'show': ([(-34, 22), (-52, 30), (-28, 20)], [(34, 22), (52, 30), (28, 20)]),
}
# How far each arm point reaches towards the camera, in robot units, where a pose needs more than the usual.
REACH = {'write': ((8, 30, 46), (8, 32, 56)), 'show': ((8, 36, 58), (8, 36, 58))}


def blend(a, b, p):
    return tuple([(x0 + (x1 - x0)*p, y0 + (y1 - y0)*p) for (x0, y0), (x1, y1) in zip(pa, pb)] for pa, pb in zip(a, b))


def robot(shop, origin, k, t=0., glance=0., unsure=False, arms='rest', happy=None, look_up=None, glow=False,
          legs=True, write_hand=False, mouth=None):
    """The robot with its neck at world point `origin` and its back on the plane y = origin.y; `k` world units per
    robot unit. Robot units follow the flat robot: the head is 116 wide, the feet are 80 below the neck. Returns
    the world position of each hand."""
    happy = not unsure if happy is None else happy
    look_up = unsure if look_up is None else look_up
    ox, oy, oz = origin
    oy -= 46*k  # The robot is 92 units deep.
    def P(lx, ly, ld=0.): return (ox + lx*k, oy - ld*k, oz - ly*k)
    bob = 3*math.sin(2*math.pi*t)
    left, right = arms if isinstance(arms, (tuple, list)) else ARMS.get(arms, ARMS['rest'])
    front = arms != 'rest'
    if legs:
        for side in (-1, 1):
            shop.coil('leg', [P(side*18, 52), P(side*21, 76)], 7.5*k, PINK)
            shop.ball('foot', P(side*24, 80, 6), (15*k, 13*k, 8*k), TEAL)
    shop.box('body', P(0, 36), (80*k, 64*k, 58*k), PINK, 20*k)
    shop.box('panel', P(0, 35, 32), (40*k, 8*k, 26*k), TEAL, 4*k)
    shop.box('panel light', P(0, 35, 36), (22*k, 6*k, 12*k), TEAL_LIGHT, 3*k)
    shop.ball('button', P(13, 35, 38), (3.2*k, 2.5*k, 3.2*k), ORANGE)
    hy = -31 - bob
    shop.box('head', P(0, hy), (116*k, 84*k, 92*k), PINK, 36*k)
    for side in (-1, 1):
        shop.ball('ear', P(side*60, hy), (11*k, 22*k, 21*k), TEAL)
        shop.ball('ear light', P(side*68, hy), (4*k, 11*k, 11*k), TEAL_LIGHT)
    tip = (6 + 2*math.sin(2*math.pi*t + 1), hy - 77)
    shop.coil('antenna', [P(0, hy - 44), P(2, hy - 58), P(5, hy - 68), P(*tip)], 3.2*k, TEAL)
    shop.ball('antenna tip', P(tip[0], tip[1] - 4), (10*k, 10*k, 10*k), '#ffd46b' if glow else TEAL,
              **({'emit': 2.5} if glow else {}))
    if glow:
        for j in range(5):
            a = -math.pi/2 + (j - 2)*.5
            shop.coil('glow', [P(tip[0] + 17*math.cos(a), tip[1] - 4 + 17*math.sin(a)),
                               P(tip[0] + 26*math.cos(a), tip[1] - 4 + 26*math.sin(a))], 2.2*k, SPARK)
    blink = (t*1.37 + .21) % 1 < .035
    gx, gy = 6*glance, -6 if look_up else 1
    for side in (-1, 1):
        ex, ey = side*22, hy - 2
        if blink:
            shop.coil('lid', [P(ex - 13, ey + 1, 43), P(ex, ey + 6, 45), P(ex + 13, ey + 1, 43)], 2.5*k, PINK_DEEP)
            continue
        shop.ball('eye', P(ex, ey, 40), (16*k, 8*k, 18*k), EYE, rough=.45)
        shop.ball('pupil', P(ex + gx, ey + 2 + gy, 46), (7.5*k, 4*k, 8*k), PUPIL, rough=.25, gloss=.6)
        shop.ball('shine', P(ex + gx - 2.6, ey - 1 + gy, 49), (2.4*k, 1.5*k, 2.4*k), '#ffffff', rough=.2)
    if unsure:
        shop.coil('brow', [P(-35, hy - 25, 42), P(-24, hy - 28, 43), P(-13, hy - 30, 42)], 2.6*k, PINK_DEEP)
        shop.coil('brow', [P(13, hy - 30, 42), P(24, hy - 28, 43), P(35, hy - 25, 42)], 2.6*k, PINK_DEEP)
    if mouth in MOUTHS:
        # Talking: the mouth takes the shape of the sound being said (lipsync.py).
        w, h = MOUTHS[mouth]
        if h <= 1:
            shop.coil('mouth', [P(-w/2, hy + 25, 42), P(0, hy + 26, 43), P(w/2, hy + 25, 42)], 2.6*k, MOUTH)
        else:
            shop.ball('mouth', P(0, hy + 25, 43), (w/2*k, 4*k, h/2*k), MOUTH, rough=.5)
            if h >= 12: shop.ball('tongue', P(0, hy + 25 + h*.22, 45.5), (w*.3*k, 2*k, h*.16*k), BLUSH)
            if mouth == 'G': shop.box('teeth', P(0, hy + 25 - h*.3, 46.5), (w*.7*k, 1.5*k, 3*k), EYE, 1*k)
    elif unsure:
        shop.ball('mouth', P(3, hy + 29, 42), (6*k, 3*k, 7*k), MOUTH)
    elif happy:
        shop.coil('smile', [P(-15, hy + 23, 42), P(-8, hy + 31, 43), P(8, hy + 31, 43), P(15, hy + 23, 42)], 2.6*k, MOUTH)
    else:
        shop.coil('mouth', [P(-10, hy + 26, 42), P(0, hy + 29, 43), P(10, hy + 26, 42)], 2.2*k, MOUTH)
    for side in (-1, 1): shop.ball('blush', P(side*41, hy + 20, 41), (8*k, 2.5*k, 5*k), BLUSH)
    hands = []
    reaches = REACH.get(arms) if isinstance(arms, str) else None
    for side, path in enumerate((left, right)):
        reach = reaches[side] if reaches else (8, 30, 46) if front else (0, 10, 18)
        if write_hand and side == 1: reach = (8, 32, 56)
        pts = [P(px, py, d) for (px, py), d in zip(path, reach)]
        shop.coil('arm', pts, 7.5*k, PINK, caps=False)
        shop.ball('hand', pts[-1], (10.8*k, 10.8*k, 10.8*k), PINK)
        shop.ball('shoulder', pts[0], (7.5*k, 7.5*k, 7.5*k), PINK)
        hands.append(Vector(pts[-1]))
    return hands


# Mouth sizes (width, height in robot units) for each lip-sync shape: A closed, B slightly open, C open,
# D wide open, E rounded, F puckered, G teeth on the lip, H tongue up.
MOUTHS = {'A': (26, 1), 'B': (26, 9), 'C': (32, 14), 'D': (36, 20), 'E': (22, 17), 'F': (14, 13), 'G': (26, 9),
          'H': (30, 13)}


# The learner (extras.py): a small clay student in a mustard tee who asks the opening question.
SKIN, HAIR, TEE, JEANS, SHOE = '#d6a07a', '#2b201c', '#f0b43c', '#3d5a80', '#f4f0e6'


def learner(shop, origin, k, t=0., asking=True, mouth=None):
    """The learner with its neck at world point `origin`; `k` world units per learner unit. About 145 units tall."""
    ox, oy, oz = origin
    oy -= 33*k  # The learner is 66 units deep.
    def P(lx, ly, ld=0.): return (ox + lx*k, oy - ld*k, oz - ly*k)
    bob = 2*math.sin(2*math.pi*t)
    for side in (-1, 1):
        shop.coil('leg', [P(side*10, 44), P(side*11, 74)], 7*k, JEANS)
        shop.ball('shoe', P(side*12, 80, 6), (11*k, 8*k, 7*k), SHOE)
    shop.box('tee', P(0, 22), (54*k, 40*k, 50*k), TEE, 16*k)
    hy = -24 - bob
    shop.ball('neck', P(0, 0, 2), (8*k, 8*k, 6*k), SKIN)
    shop.ball('head', P(0, hy), (31*k, 30*k, 33*k), SKIN)
    shop.ball('hair', P(0, hy - 9, -6), (34*k, 31*k, 30*k), HAIR)
    shop.ball('hair top', P(2, hy - 26, 4), (26*k, 12*k, 24*k), HAIR)
    shop.coil('fringe', [P(-25, hy - 12, 20), P(-8, hy - 21, 25), P(10, hy - 19, 25), P(26, hy - 10, 19)], 6*k, HAIR)
    for side in (-1, 1):
        shop.ball('ear', P(side*31, hy + 2), (5*k, 5*k, 7*k), SKIN)
        ex, ey = side*11, hy + 1
        shop.ball('eye', P(ex, ey, 28), (6.5*k, 3*k, 7.5*k), EYE, rough=.45)
        shop.ball('pupil', P(ex + 1.5, ey + 1, 31), (3.4*k, 2*k, 3.8*k), PUPIL, rough=.25, gloss=.6)
        shop.ball('shine', P(ex + .4, ey, 33), (1.2*k, .8*k, 1.2*k), '#ffffff', rough=.2)
        # Curious brows, raised while asking.
        lift = 4 if asking else 0
        shop.coil('brow', [P(side*5, hy - 9 - lift, 30), P(side*11, hy - 11 - lift, 30.5), P(side*17, hy - 9 - lift, 29)],
                  1.8*k, HAIR)
        shop.ball('blush', P(side*19, hy + 9, 27), (5*k, 2*k, 3.5*k), BLUSH)
    if mouth in MOUTHS:
        w, h = (v*.55 for v in MOUTHS[mouth])
        if h <= 1:
            shop.coil('mouth', [P(-w/2, hy + 14, 30), P(0, hy + 15, 30.5), P(w/2, hy + 14, 30)], 1.6*k, MOUTH)
        else:
            shop.ball('mouth', P(0, hy + 14, 30), (w/2*k, 2.5*k, h/2*k), MOUTH, rough=.5)
    else:
        shop.coil('smile', [P(-8, hy + 12, 30), P(-4, hy + 16, 30.5), P(4, hy + 16, 30.5), P(8, hy + 12, 30)], 1.6*k, MOUTH)
    # One hand up while asking; both down, with a thumbs-up wave, at the end.
    arms = ([(-26, 8), (-34, 26), (-32, 42)], [(26, 8), (40, -8), (44, -32 - 2*math.sin(4*math.pi*t))]) if asking else \
           ([(-26, 8), (-34, 26), (-32, 42)], [(26, 8), (38, 20), (40, 2)])
    for side, path in enumerate(arms):
        reach = (0, 6, 12) if side == 0 else (0, 14, 22)
        pts = [P(px, py, d) for (px, py), d in zip(path, reach)]
        shop.coil('sleeve', pts[:2], 7*k, TEE, caps=False)
        shop.coil('arm', pts[1:], 5.5*k, SKIN, caps=False)
        shop.ball('shoulder', pts[0], (7*k, 7*k, 7*k), TEE)
        shop.ball('hand', pts[-1], (7.5*k, 7.5*k, 7.5*k), SKIN)


def layout_robot(shop, x, y, s, depth, **pose):
    """The robot where the flat layout drew it: neck at pixel (x, y), `s` pixels per robot unit."""
    return robot(shop, world(x, y, depth), s/S, **pose)


# Flat shapes become clay models, each sitting on the shapes it covers.

class Relief:
    def __init__(self, shop, base=0.):
        self.shop, self.base, self.placed = shop, base, []
        self.words = []  # Words printed crisply over the render: (op, their place in the scene).

    def seat(self, box, thick):
        """Where a new piece with this layout box goes: on the front of whatever it overlaps."""
        x0, y0, x1, y1 = box
        back = -self.base
        for (a0, b0, a1, b1), front in self.placed:
            if a0 < x1 and x0 < a1 and b0 < y1 and y0 < b1: back = min(back, front + .012)
        self.placed.append((box, back - thick))
        return back, back - thick

    def thickness(self, w, h):
        return min(.2, max(.028, .33*min(w, h)/S))

    def slab(self, pts, colour, radius=0.):
        pts = dedupe([tuple(p) for p in pts], .5)
        if len(pts) > 2 and pts[0] == pts[-1]: pts = pts[:-1]
        if len(pts) < 3: return
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        thick = self.thickness(max(xs) - min(xs), max(ys) - min(ys))
        back, front = self.seat((min(xs), min(ys), max(xs), max(ys)), thick)
        n = len(pts)
        ring = [world(x, y) for x, y in pts]
        verts = [(v[0], back, v[2]) for v in ring] + [(v[0], front, v[2]) for v in ring]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2*n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        o = self.shop.mesh('slab', verts, faces, colour, bevel=min(thick*.42, .07))
        fix_normals(o)

    def pebble(self, box, colour):
        x0, y0, x1, y1 = box
        rx, ry = (x1 - x0)/2/S, (y1 - y0)/2/S
        thick = self.thickness(x1 - x0, y1 - y0)*1.4
        back, front = self.seat(box, thick)
        c = world((x0 + x1)/2, (y0 + y1)/2)
        self.shop.ball('pebble', (c[0], (back + front)/2, c[2]), (rx, thick/2, ry), colour)

    def ring(self, box, width, colour, radius=None):
        x0, y0, x1, y1 = box
        w = width/2
        pts = rounded_path(x0 + w, y0 + w, x1 - w, y1 - w, radius) if radius is not None else \
            [((x0 + x1)/2 + ((x1 - x0)/2 - w)*math.cos(a), (y0 + y1)/2 + ((y1 - y0)/2 - w)*math.sin(a))
             for a in (2*math.pi*j/48 for j in range(48))]
        r = w/S
        back, front = self.seat(box, 2*r)
        self.shop.coil('ring', [world(x, y, -(back + front)/2) for x, y in pts], r, colour, cyclic=True)

    def coil(self, pts, width, colour):
        r = max(.006, width/2/S)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        back, front = self.seat((min(xs) - width/2, min(ys) - width/2, max(xs) + width/2, max(ys) + width/2), 2*r)
        self.shop.coil('coil', [world(x, y, -(back + front)/2) for x, y in pts], r, colour)

    def text(self, op):
        x0, y0, x1, y1 = op['box']
        size = op['size']/S
        depth = min(.05, max(.016, size*.14))
        back, front = self.seat((x0, y0, x1, y1), depth)
        if op.get('print'):
            self.words.append((op, world((x0 + x1)/2, (y0 + y1)/2, -front)))
            return
        cx = {'l': x0, 'r': x1}.get(op['anchor'][0], (x0 + x1)/2)
        c = world(cx, (y0 + y1)/2)
        align = ({'l': 'LEFT', 'r': 'RIGHT'}.get(op['anchor'][0], 'CENTER'), 'CENTER')
        self.shop.text('text', op['text'], (c[0], (back + front)/2, c[2] - size*.05), size, op['c'], depth,
                       op.get('font'), align)

    def draw(self, op):
        kind = op['op']
        if kind == 'poly': self.slab(op['pts'], op['c'])
        elif kind == 'rrect':
            x0, y0, x1, y1 = op['box']
            self.slab(rounded_path(x0, y0, x1, y1, op.get('r', 0)), op['c'])
        elif kind == 'oval': self.pebble(op['box'], op['c'])
        elif kind == 'ring': self.ring(op['box'], op['w'], op['c'])
        elif kind == 'rring': self.ring(op['box'], op['w'], op['c'], op.get('r', 0))
        elif kind == 'coil': self.coil(op['pts'], op['w'], op['c'])
        elif kind == 'text': self.text(op)
        elif kind == 'robot':
            x, y, s = op['x'], op['y'], op['s']
            back, front = self.seat((x - 82*s, y - 120*s, x + 82*s, y + 90*s), 92*s/S)
            layout_robot(self.shop, x, y, s, -back, t=op.get('t', 0), glance=op.get('glance', 0),
                         unsure=op.get('unsure', False), arms=op.get('arms', 'rest'), mouth=op.get('mouth'))
        elif kind == 'learner':
            x, y, s = op['x'], op['y'], op['s']
            back, front = self.seat((x - 50*s, y - 70*s, x + 50*s, y + 86*s), 66*s/S)
            learner(self.shop, world(x, y, -back), s/S, t=op.get('t', 0), asking=op.get('asking', True),
                    mouth=op.get('mouth'))


def fix_normals(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()


def rounded_path(x0, y0, x1, y1, r):
    r = max(0., min(r, (x1 - x0)/2 - .01, (y1 - y0)/2 - .01))
    if r < 1: return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi/2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi/2),
                       (x0 + r, y0 + r, math.pi)):
        for j in range(7):
            a = a0 + j*math.pi/2/6
            pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return pts


# Sets.

def stage(shop, s):
    """A clay studio set in the scene's colour: a curved backdrop that turns into the table top, with the Reel's
    pattern pressed into the wall."""
    wall, ink, pattern = s['wall'], s['ink'], s['pattern']
    prof = []
    for j in range(13):
        a = j/12*math.pi/2
        prof.append((1.0 + 1.0*math.sin(a), 1.0 - 1.0*math.cos(a)))
    prof = [(-6., 0.), (1.0, 0.)] + prof[1:] + [(2.0, 9.)]
    verts, faces = [], []
    for x in (-7., 7.):
        verts += [(x, y, z) for y, z in prof]
    n = len(prof)
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    shop.mesh('backdrop', verts, faces, wall, bump=.18)
    cx, cy = s.get('centre', (341, 659))
    def on_wall(x, y, lift=0.):
        X, _, Z = world(x, y)
        return (X*1.35, 2.0 - lift, Z*1.35 + .35)
    rng = random.Random(s.get('seed', 1))
    def runs(pts, low=1.2):
        # The parts of a line that stay on the wall, above the curve down to the table.
        out, cur = [], []
        for p in pts:
            if p[2] > low: cur.append(p)
            elif cur: out.append(cur); cur = []
        if cur: out.append(cur)
        return [r for r in out if len(r) > 1]
    if pattern == 'rings':
        for radius in (184, 214, 248, 286, 330):
            pts = [on_wall(cx + radius*math.cos(a), cy + radius*math.sin(a)) for a in (2*math.pi*j/72 for j in range(73))]
            for run in runs(pts): shop.coil('ring', run, .035, ink)
    elif pattern == 'dots':
        for row, y in enumerate(range(24, 900, 52)):
            for x in range(24 + 26*(row % 2), 720, 52):
                p = on_wall(x, y)
                if p[2] < 1.3: continue
                r = (3 + 8*max(0., 1 - math.dist((x, y), (cx, cy))/600) + rng.uniform(-.6, .6))/S*1.35
                shop.ball('dot', p, (r, r*.5, r), ink)
    elif pattern == 'stripes':
        for k in range(-720, 720 + 900, 140):
            pts = [on_wall(k + .58*y, y) for y in range(0, 901, 30)]
            for run in runs(pts): shop.coil('stripe', run, .07, ink)
    else:
        for y in range(52, 900, 80):
            pts = [on_wall(x, y + 12*math.sin(x/51 + y/83)) for x in range(-40, 760, 20)]
            for run in runs(pts):
                if len(run) > 7: shop.coil('wave', run, .03, ink)  # Short leftovers looked like marks on the wall.


def bookcase(shop, at, seed=5, scale=1., skip=None):
    """A wooden bookcase 1.5 wide and 2.4 tall standing on `at` (its bottom middle). Returns where each book is."""
    x0, y0, z0 = at
    rng = random.Random(seed)
    W, D, Ht = 1.5*scale, .45*scale, 2.4*scale
    shop.box('case back', (x0, y0 + D/2, z0 + Ht/2), (W, .06*scale, Ht), WOOD_DARK, .02)
    for side in (-1, 1): shop.box('case side', (x0 + side*W/2, y0, z0 + Ht/2), (.08*scale, D, Ht + .06*scale), WOOD_LIGHT, .025)
    books = []
    for z in (0, .8, 1.6, 2.4):
        shop.box('shelf', (x0, y0, z0 + z*scale), (W + .1*scale, D + .04*scale, .07*scale), WOOD_LIGHT, .025)
        if z < 2.4:
            x = x0 - W/2 + .08*scale
            while x < x0 + W/2 - .14*scale:
                w, h = rng.choice((.1, .11, .12, .14))*scale, rng.choice((.5, .56, .6, .64))*scale
                lean = .12 if rng.random() < .1 else 0
                colour = rng.choice(BOOKS)
                centre = (x + w/2 + lean*.2*scale, y0 - .02*scale, z0 + z*scale + .035*scale + h/2)
                books.append((centre, (w, .32*scale, h), colour, lean))
                x += w + .012*scale
    for j, (centre, size, colour, lean) in enumerate(books):
        if j != skip: book(shop, centre, size, colour, lean)
    return books


def book(shop, centre, size, colour, lean=0., rot=None):
    shop.box('book', centre, size, colour, .02, rot or (0, lean, 0))
    w, d, h = size
    for dz in (-h*.32, h*.3):
        c = Vector(centre) + Vector((0, -d/2 - .003, dz))
        if rot is None and not lean: shop.box('band', tuple(c), (w*.7, .012, .022), '#fdf4dc', .005)


def window(shop, at):
    x, y, z = at
    shop.box('window', (x, y, z), (1.25, .12, 1.35), WOOD_LIGHT, .05)
    shop.box('sky', (x, y - .05, z), (1.05, .05, 1.15), '#a8d8f4', .02, emit=.7, rough=.4)
    shop.box('bar', (x, y - .1, z), (.07, .1, 1.2), WOOD_LIGHT, .02)
    shop.box('bar', (x, y - .1, z), (1.1, .1, .07), WOOD_LIGHT, .02)
    for dx, dz, r in ((-.2, .15, .14), (0, .2, .17), (.2, .14, .12)):
        shop.ball('cloud', (x + dx, y - .09, z + .15 + dz), (r*1.3, r*.4, r), '#fdfbf5', emit=.4)
    shop.box('sill', (x, y - .14, z - .71), (1.45, .32, .08), WOOD, .03)
    shop.box('pot', (x + .4, y - .16, z - .55), (.22, .22, .22), '#d8744c', .05)
    for j in range(5):
        a = -.6 + j*.3
        shop.ball('leaf', (x + .4 + .16*math.sin(a), y - .19, z - .35 + .1*math.cos(a)), (.056, .035, .105),
                  '#63bd6c' if j % 2 else '#3f9a52')


def room(shop, wall='#c3b8d8', floor='#a9896f'):
    shop.box('wall', (0, 1.7, 2.6), (12, .3, 6), wall, .05, bump=.15)
    shop.box('floor', (0, -1, -.15), (12, 8, .3), floor, .05)


# The RAG explainer in 3D, after the storyboard: the question at the desk, the book taken from the shelf, the answer
# written from it, the old source crossed out, and the open book to remember.

DESK_ROBOT = ((0, -.05, 1.24), .0075)  # The robot's neck and size, sitting behind the desk.


def desk(shop):
    shop.box('desk top', (0, -.62, .82), (4.4, 1.1, .16), WOOD_LIGHT, .06)
    shop.box('desk front', (0, -1.12, .4), (4.4, .16, .82), WOOD_DARK, .05)


def library_set(shop, i):
    room(shop)
    if i == 1:
        return bookcase(shop, (-1.05, 1.1, 0), 3, 1.25, skip=None)
    bookcase(shop, (-1.62, 1.25, 0), 5)
    window(shop, (1.5, 1.52, 2.3))
    desk(shop)


def question3d(shop, u, at, size=1.):
    s = size*(.3 + .7*ease(ramp(u, 0, .25)))
    x, y, z = at
    shop.text('question', '?', (x, y, z + .04*math.sin(u*8)), .62*s, QUESTION, .14*s, rot=(math.pi/2, 0, -.15))


def sparks3d(shop, u, at, size=1., turn=0.):
    p = ramp(u, 0, .2)
    if p <= 0: return
    x, y, z = at
    for j in (-1, 0, 1):
        a = turn + j*.55
        r0, r1 = .12*size, (.12 + .16*p)*size
        shop.coil('spark', [(x + r0*math.cos(a), y, z + r0*math.sin(a)), (x + r1*math.cos(a), y, z + r1*math.sin(a))],
                  .026*size, SPARK)


def open_book3d(shop, centre, size=1., turn=0., upright=False):
    """An open book with a teal cover. Lying on the desk, or held up with its pages to the camera."""
    x, y, z = centre
    w, d = .42*size, .3*size
    if upright:
        shop.box('cover', (x, y + .02*size, z), (2*w + .06*size, .03*size, d + .04*size), TEAL, .012)
        for side in (-1, 1):
            shop.box('page', (x + side*w/2, y - .02*size, z), (w, .05*size, d), '#fff4dc', .02, (0, 0, side*.2))
            for k in range(3):
                shop.box('line', (x + side*w*.5, y - .05*size - abs(side)*w*.06, z + d*.25 - k*d*.22), (w*.6, .006*size, .012*size),
                         '#c9b893', .002, (0, 0, side*.2))
        shop.box('bookmark', (x - w*.62, y - .05*size, z + d*.38), (.05*size, .02*size, .16*size), ORANGE, .008, (0, 0, -.2))
        if 0 < turn < 1:
            a = math.pi*turn
            shop.box('leaf', (x + w/2*math.cos(a), y - .04*size - w/2*math.sin(a), z), (w, .02*size, d), '#fff8e5', .01,
                     (0, 0, a))
        return
    shop.box('cover', (x, y, z), (2*w + .06*size, d + .04*size, .03*size), TEAL, .012)
    for side in (-1, 1):
        shop.box('page', (x + side*w/2, y, z + .035*size), (w, d, .05*size), '#fff4dc', .02, (0, side*-.12, 0))
        for k in range(3):
            shop.box('line', (x + side*w*.5, y - d*.2 + k*d*.2, z + .07*size), (w*.6, .012*size, .006*size),
                     '#c9b893', .002, (0, side*-.12, 0))
    shop.box('bookmark', (x - w*.6, y - d*.45, z + .05*size), (.05*size, .02*size, .14*size), ORANGE, .008)
    if 0 < turn < 1:
        a = math.pi*turn
        shop.box('leaf', (x + w/2*math.cos(a), y, z + .05*size + w/2*math.sin(a)), (w, d, .02*size), '#fff8e5', .01,
                 (0, -a, 0))


def library_pose(shop, i, u):
    bob = math.sin(math.tau*u)
    if i == 0:
        # The hook: a question, and no idea where the answer is.
        robot(shop, *DESK_ROBOT, t=u*2, glance=-.6, unsure=True, arms='chin')
        question3d(shop, .3 + .7*u, (.66, -.5, 1.92), .95)
        sparks3d(shop, ramp(u, .2, 1), (.92, -.5, 2.04), 1.0, -.4)
        shop.box('paper', (.05, -.82, .91), (.56, .4, .02), '#fbf3df', .008, (0, 0, .15), bump=.08)
        return
    if i == 1:
        # The robot pulls the right book off the shelf and holds it up.
        rest, grab, up = ARMS['rest'], ARMS['grab'], ARMS['reach']
        p, q = ramp(u, .02, .3), ramp(u, .55, .78)
        arms = blend(blend(rest, grab, p), up, q)
        k = .0088
        hand = robot(shop, (.5, -.05, 88*k), k, t=u*2, glance=-1 + ramp(u, .6, .75), arms=arms)[0]
        centre, size, colour, _ = BOOKS1[TAKEN]
        slide = ramp(u, .3, .55)
        pos = Vector(centre).lerp(hand + Vector((0, 0, size[2]*.3)), slide)
        pos += Vector((0, -.25*math.sin(math.pi*slide), .1*math.sin(math.pi*slide)))
        book(shop, tuple(pos), size, TAKEN_COLOUR, rot=(0, -.3*slide - .2*q, 0))
        if u > .62: sparks3d(shop, ramp(u, .62, 1), tuple(pos + Vector((.25, -.1, size[2]*.55))), 1.1, -.7)
        return
    if i == 2:
        # Retrieve, then generate: the open book feeds the answer, written line by line.
        write = ramp(u, .3, .95)
        wiggle = 6*math.sin(u*40) if .3 < u < .95 else 0
        arms = (ARMS['rest'][0], [(34, 24), (54, 34), (40 + wiggle, 40)])
        hand = robot(shop, *DESK_ROBOT, t=u*2, glance=.5, arms=arms, write_hand=True)[1]
        open_book3d(shop, (-.55, -.78, .93), 1.0, ramp(u, 0, .22))
        shop.box('paper', (.42, -.84, .91), (.56, .4, .02), '#fbf3df', .008, (0, 0, -.12), bump=.08)
        for line in range(3):
            p = min(1., max(0., write*3 - line))
            if p <= 0: break
            x0, yl = .22, -.74 - line*.08
            shop.coil('ink', [(x0, yl, .925), (x0 + .36*p, yl - .03*p, .925)], .011, ORANGE)
        tip = hand + Vector((-.02, -.04, -.08))
        shop.coil('pencil', [tuple(tip + Vector((.04, .02, .05))), tuple(tip + Vector((.12, .06, .26)))], .022, '#ffcf3f')
        shop.ball('pencil tip', tuple(tip + Vector((.03, .015, .03))), (.018, .018, .035), '#3a3f40')
        if .05 < u < .9:
            for k in range(4):
                p = (u*1.6 + k/4) % 1
                a = Vector((-.5, -1.0, .98)).lerp(Vector((.35, -1.0, .96)), p)
                shop.ball('glint', tuple(a + Vector((0, 0, .16*math.sin(math.pi*p)))), (.03, .03, .03), '#ffd46b', emit=1.5)
        if u > .9: sparks3d(shop, ramp(u, .9, 1), (.75, -.85, 1.2), .9, -.6)
        return
    if i == 3:
        # An old source can mislead: the robot is unsure, and a red cross marks the dated book.
        robot(shop, *DESK_ROBOT, t=u*2, unsure=True, arms='show')
        z = 1.06
        shop.box('old book', (0, -.82, z), (.62, .08, .38), '#9c8466', .03)
        shop.box('old page', (0, -.87, z), (.5, .03, .28), '#ddd0b6', .015)
        shop.text('date', '2019', (0, -.9, z - .02), .21, '#7d2c43', .02)
        p, q = ramp(u, .35, .55), ramp(u, .5, .7)
        if p: shop.coil('cross', [(-.2, -.93, z + .11), (-.2 + .4*p, -.93, z + .11 - .22*p)], .024, '#d63a2f')
        if q: shop.coil('cross', [(.2, -.93, z + .11), (.2 - .4*q, -.93, z + .11 - .22*q)], .024, '#d63a2f')
        question3d(shop, ramp(u, .1, 1), (.66, -.5, 1.92), .85)
        return
    # Remember: an open book held up, a happy robot.
    robot(shop, *DESK_ROBOT, t=u*2, arms='show', glow=True)
    open_book3d(shop, (0, -.86, 1.08 + .015*bob), .9, ramp(u, .05, .4), upright=True)
    sparks3d(shop, ramp(u, .3, 1), (.78, -.45, 2.0), .9, -.5)
    sparks3d(shop, ramp(u, .4, 1), (-.78, -.45, 1.95), .8, -2.6)


BOOKS1, TAKEN, TAKEN_COLOUR = [], 0, TEAL


# Camera and light.

# Props: free CC0 models from Poly Haven (props3d.py chooses and downloads them), remade in clay and stood at the
# sides of the set, so each Reel's studio looks different. Their own textures are left out: every surface is clay.

PROP_CLAY = ('#f3e3c3', '#e98a63', '#8fc7a6', '#f2c14e', '#9ec5e8', '#c9a3d9', '#f2a7b8', '#b9895f')


def load_props(props, seed):
    """One clay mesh per prop, standing on its base at the origin, about the size of a toy on the table."""
    import bmesh
    rng = random.Random(seed)
    meshes = []
    for prop in props:
        try:
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=prop['path'])
            new = [o for o in bpy.data.objects if o not in before]
            bm = bmesh.new()
            colours = rng.sample(PROP_CLAY, 3)
            part = 0
            for o in new:
                if o.type != 'MESH': continue
                me = o.data.copy()
                me.transform(o.matrix_world)
                start = len(bm.faces)
                bm.from_mesh(me)
                bm.faces.ensure_lookup_table()
                for f in bm.faces[start:]: f.material_index = part % 3
                part += 1
                bpy.data.meshes.remove(me)
            for o in new:
                data = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if isinstance(data, bpy.types.Mesh) and data.users == 0: bpy.data.meshes.remove(data)
            if not bm.verts:
                bm.free(); continue
            xs, ys, zs = zip(*(v.co[:] for v in bm.verts))
            w, d, h = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
            k = min(.8/max(h, 1e-3), .75/max(w, 1e-3), .75/max(d, 1e-3))
            centre = Vector(((max(xs) + min(xs))/2, (max(ys) + min(ys))/2, min(zs)))
            for v in bm.verts: v.co = (v.co - centre)*k
            me = bpy.data.meshes.new('prop ' + prop.get('name', ''))
            bm.to_mesh(me); bm.free()
            for f in me.polygons: f.use_smooth = True
            for c in colours: me.materials.append(clay(c, bump=.22))
            me.use_fake_user = True
            meshes.append(me)
        except Exception as e:
            print('Prop not used:', prop.get('name'), type(e).__name__, flush=True)
    return meshes


def dress(shop, s, meshes):
    """Two props at the back corners of the table, half out of frame, behind the scene's picture."""
    if not meshes: return
    i = s.get('index', 0)
    rng = random.Random(s.get('seed', 1))
    for side, j in ((-1, i), (1, i + 1)):
        me = meshes[j % len(meshes)]
        if side == 1 and len(meshes) > 1 and me is meshes[i % len(meshes)]: me = meshes[(j + 1) % len(meshes)]
        o = bpy.data.objects.new('prop', me)
        o.location = (side*rng.uniform(1.18, 1.3), rng.uniform(.35, .6), 0.)
        o.rotation_euler = (0, 0, -side*rng.uniform(.25, .6))
        shop.link(o, None)


def look_from(cam, eye, target):
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def setup(size, samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 2, 1, 1
    sc.cycles.denoising_quality = 'BALANCED'
    sc.cycles.denoising_prefilter = 'FAST'
    sc.cycles.use_fast_gi = True  # Bounce light approximated: the same soft look, about a third quicker.
    sc.cycles.adaptive_threshold = .1
    sc.cycles.transmission_bounces = sc.cycles.volume_bounces = 0
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = 'PNG'
    # Keeps each clay colour true, with highlights rolled off instead of clipped.
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    cam = bpy.data.cameras.new('camera')
    cam.sensor_fit = 'VERTICAL'
    cam.dof.use_dof = True
    co = bpy.data.objects.new('camera', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    lights = []
    # A soft key from the top left, a cool fill from the right and a light from above and behind.
    for name, loc, size_, energy, colour in (('key', (-2.8, -3.8, 4.4), 3.2, 470, (1, .96, .9)),
                                            ('fill', (3.2, -3.2, 2.3), 3.6, 130, (.88, .92, 1)),
                                            ('top', (.4, .2, 5.4), 2.2, 150, (1, 1, 1))):
        l = bpy.data.lights.new(name, 'AREA'); l.size, l.energy, l.color = size_, energy, colour
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
        look_from(o, loc, (0, -.2, 1.3))
        lights.append(o)
    w = bpy.data.worlds.new('world'); sc.world = w; w.use_nodes = True
    return sc, co


def frame_camera(co, scene, u):
    """A slow push and a slight sideways drift over the scene, so the models turn a little as the camera moves."""
    cam = co.data
    if scene['set'] == 'library':
        i = scene['library']
        # The robot's head sits between the heading and the captions; what it holds stays above the captions.
        target, eye, fov = ((-.05, -.2, 1.2), (.5, -5.9, 1.85), 52) if i == 1 else ((0, -.35, 1.3), (.22, -4.6, 1.98), 52)
    else:
        target, eye, fov = (0, -.15, .78), (0, -7.0, 1.75), 41
    side = 1 if scene.get('index', 0) % 2 == 0 else -1
    p = smooth(u)
    e = Vector(eye)
    t = Vector(target)
    d = e - t
    d *= 1 - .07*p
    yaw = math.radians(4*side*(p - .5))
    d = Vector((d.x*math.cos(yaw) - d.y*math.sin(yaw), d.x*math.sin(yaw) + d.y*math.cos(yaw), d.z))
    look_from(co, tuple(t + d), tuple(t))
    cam.angle = math.radians(fov)
    cam.dof.focus_distance = d.length
    cam.dof.aperture_fstop = 2.6


def print_place(sc, co, op, at):
    """Where the camera sees a printed word: its centre as fractions of the frame, and its size against the layout's."""
    from bpy_extras.object_utils import world_to_camera_view
    a = world_to_camera_view(sc, co, Vector(at))
    b = world_to_camera_view(sc, co, Vector((at[0], at[1], at[2] + 1)))
    tall = abs(b.y - a.y)*sc.render.resolution_y/sc.render.resolution_x*3  # 1 unit is 240 of the layout's 720 pixels.
    return {'text': op['text'], 'font': op.get('font'), 'size': op['size']*tall, 'c': op['c'], 'x': a.x, 'y': 1 - a.y}


def tint_world(colour, strength=.5):
    w = bpy.context.scene.world
    bg = w.node_tree.nodes['Background']
    c = lin(colour)
    bg.inputs['Color'].default_value = (c[0]*.8 + .1, c[1]*.8 + .1, c[2]*.8 + .1, 1)
    bg.inputs['Strength'].default_value = strength


def main(plan_path, out_dir):
    plan = json.loads(Path(plan_path).read_text())
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    unit_sphere()
    sc, co = setup(tuple(plan.get('size', (480, 854))), plan.get('samples', 3))
    sets, poses = Shop('set'), Shop('pose')
    props = load_props(plan.get('props') or [], plan.get('props_seed', 1))
    started, current = time.time(), None
    frames = plan['frames']
    for n, f in enumerate(frames):
        scene = plan['scenes'][f['scene']]
        if f['scene'] != current:
            current = f['scene']
            sets.clear()
            if scene['set'] == 'library':
                global BOOKS1, TAKEN
                BOOKS1 = library_set(sets, scene['library']) or []
                if BOOKS1:
                    TAKEN = max(range(len(BOOKS1)), key=lambda j: (BOOKS1[j][0][2] > 1.0 and BOOKS1[j][0][2] < 2.0, BOOKS1[j][0][0]))
                    # The taken book leaves a gap: rebuild the case without it.
                    sets.clear(); room(sets); BOOKS1 = bookcase(sets, (-1.05, 1.1, 0), 3, 1.25, skip=TAKEN)
                tint_world('#c3b8d8', .45)
            else:
                stage(sets, scene)
                dress(sets, scene, props)
                tint_world(scene['wall'], .4)
        built = time.time()
        poses.clear()
        relief = None
        if scene['set'] == 'library':
            library_pose(poses, scene['library'], f['u'])
        else:
            relief = Relief(poses, base=.35)
            for op in f['ops']: relief.draw(op)
        frame_camera(co, scene, f['u'])
        sc.render.filepath = str(out/f'{f["key"]}.png')
        building = time.time() - built
        bpy.ops.render.render(write_still=True)
        if relief and relief.words:
            (out/f'{f["key"]}.json').write_text(json.dumps([print_place(sc, co, op, at) for op, at in relief.words]))
        if n % 10 == 0 or n == len(frames) - 1:
            done = time.time() - started
            print(f'3D frame {n + 1}/{len(frames)}, {done/(n + 1):.1f} s a frame ({building:.2f} s building)', flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(args[0], args[1])
