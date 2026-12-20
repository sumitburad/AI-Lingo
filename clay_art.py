"""Claymation pieces that have no flat twin: the clay robot, the sets behind every picture and the RAG explainer's
library. The other pictures in motion.py and lesson_art.py are drawn in clay by the code that draws them flat."""

import math
import random

import numpy as np
from PIL import Image, ImageDraw

from clay import GAMMA, LIGHT, Clay, linear
from motion import H, W, ORANGE, Ink, curve, ramp

# The robot, as in the storyboard: pink clay, teal ears, antenna and chest panel, googly eyes.
PINK, PINK_DEEP, BLUSH = '#f39cb0', '#d4708a', '#f07f9b'
TEAL, TEAL_LIGHT = '#2fb3ab', '#86dcd3'
EYE, PUPIL, MOUTH = '#fbf8f0', '#1d2327', '#7d2c43'
SPARK, QUESTION = '#ffd23f', '#ff8a3d'


def arm(o, path, colour=PINK, width=15):
    # A rolled coil of clay with a round mitten at its end.
    o.line(path, colour, width)
    x, y = path[-1]
    o.oval(x, y, width*.72, width*.72, colour)


ARMS = {
    # Shoulder, elbow, hand for the left and right arm, in the robot's own units.
    'rest': ([(-36, 22), (-50, 40), (-48, 58)], [(36, 22), (50, 40), (48, 58)]),
    'chin': ([(-36, 22), (-50, 40), (-48, 58)], [(34, 24), (46, 44), (16, 18)]),
    'reach': ([(-34, 20), (-64, -8), (-84, -54)], [(36, 22), (50, 40), (48, 58)]),
    'write': ([(-36, 22), (-50, 40), (-48, 58)], [(34, 24), (54, 50), (34, 70)]),
    'hold': ([(-34, 24), (-48, 48), (-26, 60)], [(34, 24), (48, 48), (26, 60)]),
    'cheer': ([(-34, 20), (-62, -6), (-70, -46)], [(34, 20), (62, -6), (70, -46)]),
    'grab': ([(-34, 20), (-62, 12), (-90, 4)], [(36, 22), (50, 40), (48, 58)]),
}


def blend(a, b, p):
    # Halfway poses between two arm positions.
    return tuple([(x0 + (x1 - x0)*p, y0 + (y1 - y0)*p) for (x0, y0), (x1, y1) in zip(pa, pb)] for pa, pb in zip(a, b))


def clay_robot(o, t, glance=0, unsure=False, arms='rest', happy=None, look_up=None, legs=True, glow=False):
    """The clay robot. `t` keeps it bobbing and blinking, `glance` turns its eyes (-1 left, 1 right), and `unsure`
    gives it a worried look. `arms` is one of ARMS."""
    happy = not unsure if happy is None else happy
    look_up = unsure if look_up is None else look_up
    bob = 3*math.sin(2*math.pi*t)
    left, right = arms if isinstance(arms, tuple) else ARMS.get(arms, ARMS['rest'])
    front = arms != 'rest'
    if legs:
        for side in (-1, 1):
            o.line([(side*18, 54), (side*21, 76)], PINK, 15)
            o.oval(side*24, 80, 15, 8, TEAL)
    if not front:
        arm(o, left); arm(o, right)
    o.box(-40, 8, 40, 64, PINK, 22)
    o.box(-20, 22, 20, 48, TEAL, 8)
    o.box(-11, 29, 11, 41, TEAL_LIGHT, 5)
    o.oval(13, 35, 3, 3, ORANGE)
    h = o.at(0, bob)
    # Ears and antenna sit behind the head.
    for side in (-1, 1):
        h.oval(side*62, -30, 13, 20, TEAL)
        h.oval(side*66, -30, 5, 10, TEAL_LIGHT)
    tip = (6 + 2*math.sin(2*math.pi*t + 1), -106)
    h.line(curve((0, -72), (2, -84), (5, -94), tip, 8), TEAL, 6)
    h.oval(tip[0], tip[1] - 3, 10, 10, '#ffd46b' if glow else TEAL)
    if glow:
        for k in range(5):
            a = -math.pi/2 + (k - 2)*.5
            h.line([(tip[0] + 17*math.cos(a), tip[1] - 3 + 17*math.sin(a)),
                    (tip[0] + 25*math.cos(a), tip[1] - 3 + 25*math.sin(a))], SPARK, 4)
    h.box(-58, -76, 58, 14, PINK, 40)
    # The face: googly eyes that follow the story, a worried or happy brow, a mouth.
    blink = (t*1.37 + .21) % 1 < .035  # Now and then, not on the beat.
    gx, gy = 6*glance, -6 if look_up else 1
    for side in (-1, 1):
        x = side*22
        if blink:
            h.line(curve((x - 13, -32), (x - 6, -26), (x + 6, -26), (x + 13, -32), 8), PINK_DEEP, 4)
            continue
        h.oval(x, -33, 16, 18, EYE)
        h.oval(x + gx, -31 + gy, 7.5, 8, PUPIL)
        h.oval(x + gx - 2.6, -34 + gy, 2.4, 2.4, '#ffffff')
    if unsure:
        h.line([(-35, -56), (-13, -61)], PINK_DEEP, 5)
        h.line([(13, -61), (35, -56)], PINK_DEEP, 5)
        h.oval(3, -2, 6, 7, MOUTH)
    elif happy:
        h.line(curve((-15, -8), (-8, 2), (8, 2), (15, -8), 10), MOUTH, 5)
    else:
        h.line(curve((-10, -5), (-4, -1), (4, -1), (10, -5), 8), MOUTH, 4)
    for side in (-1, 1): h.oval(side*41, -11, 8, 5, BLUSH)
    if front:
        arm(o, left); arm(o, right)


def question(o, u, x, y, size=1.):
    # An orange clay question mark that pops in and bobs.
    s = size*(.3 + .7*ease(ramp(u, 0, .25)))
    q = o.at(x, y + 4*math.sin(u*8), s)
    q.line(curve((-14, -16), (-14, -36), (16, -38), (16, -18), 14) + curve((16, -18), (16, -6), (0, -4), (0, 12), 8),
           QUESTION, 11)
    q.oval(0, 30, 7, 7, QUESTION)


def sparks(o, u, x, y, size=1., turn=0.):
    # Three short yellow strokes: something just clicked.
    p = ramp(u, 0, .2)
    if p <= 0: return
    for k in (-1, 0, 1):
        a = turn + k*.55
        r0, r1 = 14*size, (14 + 18*p)*size
        o.line([(x + r0*math.cos(a), y + r0*math.sin(a)), (x + r1*math.cos(a), y + r1*math.sin(a))], SPARK, 6*size)


def ease(x):
    x = min(1, max(0, x)) - 1
    return 1 + 2.7*x**3 + 1.7*x**2


# The sets.

def fbm(h, w, seed, scales=((160, 1.), (60, .5), (18, .18))):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    for size, weight in scales:
        small = rng.standard_normal((h//size + 3, w//size + 3)).astype(np.float32)
        img = Image.fromarray(small).resize(((w//size + 3)*size, (h//size + 3)*size), Image.Resampling.BICUBIC)
        out += weight*np.asarray(img, np.float32)[size:size + h, size:size + w]
    return out/out.std()


def wall(colour, seed, light=(300, 520)):
    """A plaster wall in one colour, lit from the top left, with a pool of light behind the picture."""
    height = fbm(H, W, seed)*2.2
    gy, gx = np.gradient(height)
    inv = 1/np.sqrt(gx*gx + gy*gy + 1)
    diffuse = np.clip(((-gx*LIGHT[0] - gy*LIGHT[1] + LIGHT[2])*inv + .3)/1.3, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pool = np.exp(-(((xx - light[0])/520)**2 + ((yy - light[1])/640)**2))
    shade = (.62 + .55*diffuse)*(.72 + .42*pool)
    out = linear(colour)[None, None, :]*shade[..., None]
    return np.clip(out, 0, 1)**(1/GAMMA)


def clay_set(look, i):
    """The set behind scene i: a plaster wall in the scene's colour with the Reel's pattern pressed into it."""
    base, ink, _, _ = look.palette(i)
    im = Image.fromarray((wall(base, 40 + look.n*5 + i)*255 + .5).astype(np.uint8))
    c = Clay(im, seed=900 + i, far=(4, 7, 5., .22))
    mask = Image.new('L', (2*W, 2*H))
    d = ImageDraw.Draw(mask)
    cx, cy = [(333, 673), (250, 655), (373, 680), (385, 665), (336, 654)][i % 5]
    rng = random.Random(24 + i)
    if look.pattern == 'rings':
        for radius in (184, 214, 248, 286, 330):
            d.ellipse((2*(cx - radius), 2*(cy - radius), 2*(cx + radius), 2*(cy + radius)), outline=255, width=20)
        r = 5
    elif look.pattern == 'dots':
        for row, y in enumerate(range(24, H, 46)):
            for x in range(24 + 23*(row % 2), W, 46):
                rr = 3 + 8*max(0., 1 - math.dist((x, y), (cx, cy))/600) + rng.uniform(-.6, .6)
                d.ellipse((2*(x - rr), 2*(y - rr), 2*(x + rr), 2*(y + rr)), fill=255)
        r = 4
    elif look.pattern == 'stripes':
        for k in range(-W, W + H, 120):
            d.polygon([(2*k, 0), (2*(k + 34), 0), (2*(k + 34 + .58*H), 2*H), (2*(k + .58*H), 2*H)], fill=255)
        r = 6
    else:
        for y in range(52, H, 74):
            d.line([(2*x, 2*(y + 12*math.sin(x/51 + y/83 + i))) for x in range(-12, W + 24, 8)], fill=255, width=18,
                   joint='curve')
        r = 4.5
    m = np.asarray(mask.reduce(2), np.float32)/255
    c.lay(0, 0, m, ink, r, relief=.6, seed=77 + i)
    c.flush()
    # A shallow focus keeps the set behind the models.
    from PIL import ImageFilter
    return im.filter(ImageFilter.GaussianBlur(1.1))


# The RAG explainer's library, after the storyboard: a question at the desk, a book from the shelf, the answer
# written from it.

LILAC_WALL = '#c3b8d8'
CLOSE = (-24, 1004, 1.42)  # The bookcase up close, for the scene where a book is taken.
WOOD_LIGHT, WOOD, WOOD_DARK = '#cf935f', '#b37548', '#875335'
BOOKS = ('#b8a4e3', '#8fd3b9', '#5cbcb3', '#f2cf72', '#f4a685', '#ea98ad', '#9ac6ee', '#d6b48a')
POT, LEAF, LEAF_DARK = '#d8744c', '#63bd6c', '#3f9a52'
PANE, CLOUD, SHEET = '#a8d8f4', '#fdfbf5', '#fbf3df'
TAKEN_BOOK, OLD_BOOK = '#2fb3ab', '#9c8466'


def library_look():
    # Light headings on stickers over the lilac wall in every scene.
    from motion import Look, light
    look = Look(2)
    look.theme = [light(('#c3b8d8', '#b4a8cc'), ORANGE)]
    look.layout, look.pattern, look.ending = 'sticker', 'dots', 0
    return look


def book(o, x, y, w, h, colour, angle=0., band='#fdf4dc'):
    # A closed book seen from its spine, turned by `angle` around its middle.
    c, s = math.cos(angle), math.sin(angle)
    def turn(points): return [(x + px*c - py*s, y + px*s + py*c) for px, py in points]
    o.poly(turn([(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]), colour, 0)
    for py in (-h*.32, h*.3):
        o.line(turn([(-w*.34, py), (w*.34, py)]), band, max(2.5, w*.12))


SHELVES = (-290, -148, 0)


def shelf_books(seed):
    """Where each book stands in a bookcase, the same every time for one seed: (row, x, width, height, colour, lean)."""
    rng = random.Random(seed)
    out = []
    for r, floor in enumerate(SHELVES):
        x = 16
        while True:
            w = rng.choice((22, 24, 26, 28, 32))
            if x + w > 226: break
            h = rng.choice((84, 92, 100, 106, 112)) if r else rng.choice((96, 104, 112))
            lean = .14 if rng.random() < .12 and x > 40 else 0.
            out.append((r, x + w/2, w, h, rng.choice(BOOKS), lean))
            x += w + rng.choice((1, 2, 3))
    return out


def bookcase(o, seed, skip=None):
    """A wooden bookcase 240 wide and 420 tall, standing on (0, 0). `skip` leaves out one book, by its index."""
    o.box(-4, -424, 244, 6, WOOD_DARK, 12)
    for k, (r, x, w, h, colour, lean) in enumerate(shelf_books(seed)):
        if k != skip:
            book(o, x + lean*30, SHELVES[r] - h/2 + lean*4, w, h, colour, lean)
    for side in (-14, 230):
        o.box(side, -432, side + 24, 10, WOOD_LIGHT, 9)
    o.box(-18, -444, 258, -416, WOOD_LIGHT, 9)
    for floor in SHELVES:
        o.box(-8, floor, 248, floor + 18, WOOD_LIGHT, 6)


def taken(seed):
    # The book the robot takes: the last one on the middle shelf, by the robot's side of the case.
    books = shelf_books(seed)
    return max((k for k, b in enumerate(books) if b[0] == 1), key=lambda k: books[k][1])


def window(o):
    # A window with sky and a cloud, a sill and a little plant: 200 by 230 from its top-left corner.
    o.box(0, 0, 200, 220, WOOD_LIGHT, 14)
    o.box(16, 16, 184, 204, PANE, 6)
    for x, y, r in ((70, 80, 22), (96, 70, 28), (124, 82, 20), (96, 90, 24)):
        o.oval(x, y, r*1.25, r, CLOUD)
    o.box(92, 14, 108, 206, WOOD_LIGHT, 4)
    o.box(14, 104, 186, 118, WOOD_LIGHT, 4)
    o.box(-16, 206, 216, 232, WOOD, 8)
    p = o.at(160, 206)
    for a, l in ((-1.9, 46), (-1.45, 58), (-1.1, 44), (-1.65, 36), (-1.25, 40)):
        tip = (l*math.cos(a), -18 + l*math.sin(a))
        p.line([(0, -22), tip], LEAF_DARK, 5)
        p.oval(tip[0], tip[1], 9, 14, LEAF if a < -1.4 else LEAF_DARK)
    p.poly([(-24, -34), (24, -34), (18, 0), (-18, 0)], POT, 0)
    p.box(-28, -40, 28, -28, POT, 5)


def sprite(draw, size=(W, H), far=(0, 0, 1., 0)):
    """Clay drawn once on a transparent layer, to be laid on many frames: (image, x, y)."""
    im = Image.new('RGBA', size)
    c = Clay(im, far=far)
    draw(Ink(c, 0, 0))
    c.flush()
    box = im.getbbox() or (0, 0, 1, 1)
    return im.crop(box), box[0], box[1]


_desk = {}


def desk():
    # The desk in front of the robot, drawn once and laid over it in every desk scene.
    if 'desk' not in _desk:
        def draw(o):
            o.box(-60, 806, W + 60, H + 60, WOOD_DARK, 26)
            o.box(-60, 770, W + 60, 830, WOOD_LIGHT, 24)
            for y, x0, x1 in ((786, 30, 250), (800, 360, 700), (790, 470, 620), (810, 90, 300)):
                o.line(curve((x0, y), ((2*x0 + x1)/3, y - 3), ((x0 + 2*x1)/3, y + 3), (x1, y)), '#bf8656', 3)
        _desk['desk'] = sprite(draw)
    return _desk['desk']


def library(i):
    """The set behind scene i of the RAG explainer, already lit, with a soft focus for depth."""
    from PIL import ImageFilter
    im = Image.fromarray((wall(LILAC_WALL, 7 + i, light=(330, 560))*255 + .5).astype(np.uint8))
    c = Clay(im, seed=500 + i, far=(8, 13, 10., .28))
    o = Ink(c, 0, 0)
    if i == 1:
        # Close to the shelf: the robot takes a book from it.
        bookcase(o.at(*CLOSE), 3, skip=taken(3))
        c.flush()
        return im.filter(ImageFilter.GaussianBlur(.6))
    bookcase(o.at(-92, 930, 1.05), 5)
    window(o.at(552, 424, .86))
    c.flush()
    return im.filter(ImageFilter.GaussianBlur(1.6))


def sheet(o, writing=0., colour=SHEET):
    # A sheet of paper lying on the desk, seen at a slant, and the answer being written on it.
    o.poly([(-70, -22), (62, -28), (80, 20), (-82, 26)], colour, 0)
    for k in range(3):
        p = clamp01(writing*3 - k)
        if p <= 0: break
        y = -12 + k*12
        o.line([(-52 + 2*k, y + 2), (-52 + 2*k + (96 - 22*(k == 2))*p, y - 1)], ORANGE, 3.5)


def pencil(o, angle=-.9):
    # A yellow pencil whose point is at (0, 0).
    c, s = math.cos(angle), math.sin(angle)
    def turn(points): return [(px*c - py*s, px*s + py*c) for px, py in points]
    o.poly(turn([(14, -5), (66, -5), (66, 5), (14, 5)]), '#ffcf3f', 0)
    o.poly(turn([(66, -5), (74, -5), (74, 5), (66, 5)]), '#c9ccc4', 0)
    o.poly(turn([(74, -5), (84, -5), (84, 5), (74, 5)]), '#f29bb0', 0)
    o.poly(turn([(14, -5), (0, 0), (14, 5)]), '#f6d9b0', 0)
    o.poly(turn([(5, -2), (0, 0), (5, 2)]), '#3a3f40', 0)


def clamp01(x):
    return min(1., max(0., x))


def library_art(d, i, u):
    """The RAG explainer's five scenes: the question, the book taken from the shelf, the answer written from it,
    the old source, and the open book to remember."""
    o = Ink(d, 0, 0)
    bob = math.sin(math.tau*u)
    seat = o.at(366, 690, 1.55)  # The robot at the desk.
    if i == 0:
        # The hook: a question, and no idea where the answer is.
        clay_robot(seat, u*2, -.6, True, 'chin')
        question(o, .3 + .7*u, 506, 512 - 6*ramp(u, 0, .3), 1.4)  # Already there in frame one.
        sparks(o, ramp(u, .2, 1), 506, 512, 1.3, -.4)
        d.paste(*desk())
        sheet(o.at(352, 826, 1.25))
        return
    if i == 1:
        # The robot pulls the right book off the shelf and holds it up.
        rest, grab, up = ARMS['rest'], ARMS['grab'], ARMS['reach']
        p, q = ramp(u, .02, .3), ramp(u, .55, .78)
        arms = blend(blend(rest, grab, p), up, q)
        d.shadow(522, 862, 104, 15)
        robot = o.at(522, 744, 1.45)
        clay_robot(robot, u*2, -1 + ramp(u, .6, .75), False, arms)
        hand = robot.pts([arms[0][-1]])[0]
        r, x, w, h, _, _ = shelf_books(3)[taken(3)]
        sx, sy = o.at(*CLOSE).pts([(x, SHELVES[r] - h/2)])[0]
        bw, bh = w*CLOSE[2], h*CLOSE[2]
        slide = ramp(u, .3, .55)
        bx = sx + (hand[0] - sx)*slide
        by = sy + (hand[1] - bh*.3 - sy)*slide - 26*math.sin(math.pi*slide)
        book(o, bx, by, bw, bh, TAKEN_BOOK, -.3*slide)
        if u > .62: sparks(o, ramp(u, .62, 1), bx + bw*.8, by - bh*.5, 1.2, -.7)
        return
    if i == 2:
        # Retrieve, then generate: the open book feeds the answer, written line by line.
        write = ramp(u, .3, .95)
        wiggle = 5*math.sin(u*40) if .3 < u < .95 else 0
        rest, w = ARMS['rest'], ARMS['write']
        arms = (rest[0], [w[1][0], w[1][1], (w[1][2][0] + wiggle, w[1][2][1])])
        clay_robot(seat, u*2, .5, False, arms)
        d.paste(*desk())
        from motion import open_book
        open_book(o.at(176, 806, .66), 1, ramp(u, 0, .22), hours=False)
        sheet(o.at(472, 834, 1.3), write)
        hand = seat.pts([arms[1][-1]])[0]
        pencil(o.at(hand[0] - 12, hand[1] + 30, 1.3), -2.2)
        trail = curve((206, 752), (280, 680), (380, 690), (452, 800), 30)
        if .05 < u < .9:
            for k in range(4):
                x, y = trail[round(((u*1.6 + k/4) % 1)*(len(trail) - 1))]
                o.oval(x, y, 7, 7, '#ffd46b')
        if u > .9: sparks(o, ramp(u, .9, 1), 590, 760, 1.1, -.6)
        return
    if i == 3:
        # An old source can mislead: the robot is unsure, and a red cross marks the dated book.
        clay_robot(seat, u*2, 0, True, 'hold')
        d.paste(*desk())
        b = o.at(366, 806, 1.2)
        b.box(-80, -62, 80, 44, OLD_BOOK, 12)
        b.box(-68, -50, 68, 32, '#ddd0b6', 8)
        b.text(0, -9, '2019', 40, '#7d2c43')
        p, q = ramp(u, .35, .55), ramp(u, .5, .7)
        if p: b.line([(-56, -42), (-56 + 112*p, -42 + 70*p)], '#d63a2f', 10)
        if q: b.line([(56, -42), (56 - 112*q, -42 + 70*q)], '#d63a2f', 10)
        question(o, ramp(u, .1, 1), 506, 512, 1.3)
        return
    # Remember: an open book, a happy robot.
    clay_robot(seat, u*2, 0, False, 'hold', glow=True)
    d.paste(*desk())
    from motion import open_book
    open_book(o.at(366, 818 - 6*bob, .86), 1, ramp(u, .05, .4), hours=False)
    sparks(o, ramp(u, .3, 1), 516, 508, 1.3, -.5)
    sparks(o, ramp(u, .4, 1), 216, 520, 1.1, -2.6)
