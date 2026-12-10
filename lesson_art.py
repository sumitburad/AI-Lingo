"""Illustrations for the evening lessons: the word card, and the driving and cooking worlds of the Ai Lingo analogies."""

import math
import re

from PIL import Image, ImageDraw

from motion import (FONT_DIR, INK, LILAC, MINT, ORANGE, PAPER, RED, SKY, VISUALS, W, Ink, choose_visual, clamp, curve, face,
                    ramp, robot, star, topic_art, wrap)

GOLD, STEEL, WOOD, ROAD, CREAM = '#ffd46b', '#d2d8c9', '#c98a4b', '#3a4f52', '#fff8e5'
# DejaVu Sans Condensed Bold: more words per line on the on-screen cards.
CARD_FONT = str(FONT_DIR / 'DejaVuSansCondensed-Bold.ttf')


def short_name(term):
    # "Neural Processing Unit (NPU)" is tagged NPU; "Entropy (Information Theory)" is tagged Entropy.
    m = re.fullmatch(r'(.+?)\s*\((.+)\)', term)
    if not m: return term
    return m[2] if re.fullmatch(r'(?=.*[A-Z].*[A-Z])[A-Za-z]{2,6}', m[2]) else m[1]


def fit(text, style, width, rows, size, least, height=math.inf):
    while True:
        f = face(style, size)
        lines = wrap(text, f, width)
        fits = len(lines) <= rows and len(lines)*(size+5) <= height and max(f.getlength(x) for x in lines) <= width
        if fits or size <= least: return size, lines
        size -= 1


def turned(points, angle, cx, cy):
    c, s = math.cos(angle), math.sin(angle)
    return [(cx + x*c - y*s, cy + x*s + y*c) for x, y in points]


def along(points, p):
    # The first part of a path, ending at the point reached.
    left = clamp(p)*sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        step = math.dist(a, b)
        k = min(1, left/step)
        out.append((a[0] + (b[0]-a[0])*k, a[1] + (b[1]-a[1])*k))
        if k < 1: break
        left -= step
    return out


def chef(o, u, glance=0):
    robot(o, u*4, glance)
    for x, y in ((-34,-84), (30,-84), (-2,-99)): o.oval(x, y, 27, 25, PAPER)
    o.box(-45, -81, 41, -53, PAPER, 6)


# Driving

def car(o, spin):
    o.poly([(-72,-6), (-48,-64), (36,-64), (70,-6)], ORANGE)
    o.poly([(-54,-10), (-37,-52), (29,-52), (50,-10)], INK, 0)
    for x in (-18, 12): o.oval(x, -30, 5, 10, MINT, w=0)
    o.box(-114, -10, 114, 46, ORANGE, 20)
    o.box(90, 4, 116, 22, GOLD, 6, 3)
    o.box(-116, 4, -98, 22, RED, 5, 3)
    o.line([(-6,0), (-6,38)], INK, 3)
    o.line([(8,10), (24,10)], INK, 4)
    for x in (-62, 62):
        o.oval(x, 48, 29, 29, INK, w=0)
        o.oval(x, 48, 14, 14, PAPER, w=0)
        for k in range(3):
            a = spin + k*math.pi/3
            dx, dy = 14*math.cos(a), 14*math.sin(a)
            o.line([(x-dx,48-dy), (x+dx,48+dy)], INK, 3)


def road(o, u):
    gone = u*900
    for j in range(5):
        x = (j*170 - gone*.5) % 850 - 425
        o.box(x-6, 0, x+6, 76, WOOD, 2, 3)
        o.oval(x, -16, 36, 47, MINT)
    o.box(-460, 74, 460, 142, ROAD, 0, 0)
    for y in (74, 142): o.line([(-460,y), (460,y)], INK, 5)
    for j in range(9):
        x = (j*110 - gone) % 990 - 495
        o.poly([(x,104), (x+56,104), (x+50,114), (x-6,114)], PAPER, 0)
    car(o.at(-6, 22 + 2*math.sin(u*70), 1.12), u*26)


def city_map(o, u):
    edges = (-190, -64, 64, 190)
    for k in range(3):
        l, r = edges[k], edges[k+1]
        a, b = (16, 0) if k % 2 else (0, 16)
        o.poly([(l,-136+a), (r,-136+b), (r,118+b), (l,118+a)], '#f6e3b6' if k % 2 else PAPER)
    for street in (((-182,-58), (182,-44)), ((-182,46), (182,58)), ((-116,-120), (-106,124)), ((18,-114), (30,126)),
                   ((122,-118), (132,122))):
        o.line(street, '#d8c596', 10)
    o.box(-86, -36, 2, 32, MINT, 9, 0)
    o.oval(80, 94, 26, 18, SKY, w=0)
    route = [(-154,50), (-108,51), (-113,-55), (21,-50), (27,53), (129,57), (125,-46)]
    trail = along(route, ramp(u, .05, .84))
    o.line(trail, INK, 16)
    o.line(trail, ORANGE, 9)
    o.oval(*route[0], 13, 13, MINT)
    x, y = route[-1]
    y -= 12*abs(math.sin(u*22)) if u > .84 else 0
    o.poly([(x-21,y-38), (x,y), (x+21,y-38)], RED)
    o.oval(x, y-48, 26, 26, RED)
    o.poly([(x-18,y-40), (x,y-8), (x+18,y-40)], RED, 0)
    o.oval(x, y-48, 10, 10, PAPER, w=0)
    if u < .84: o.oval(*trail[-1], 15, 15, ORANGE)


def signs(o, u):
    for x, top in ((-124,20), (24,-20)): o.box(x-8, top, x+8, 146, STEEL, 3)
    o.box(-170, -152, -78, 30, INK, 20, 0)
    lit = 0 if u < .4 else 1 if u < .62 else 2
    for k, color in enumerate((RED, GOLD, MINT)): o.oval(-124, -116+k*55, 23, 23, color if k == lit else ROAD, w=0)
    for radius, color in ((80, RED), (68, None)):
        points = [(24 + radius*math.cos(math.pi/8 + k*math.pi/4), -70 + radius*math.sin(math.pi/8 + k*math.pi/4)) for k in range(8)]
        if color: o.poly(points, color, 5)
        else: o.line(points + points[:1], PAPER, 4)
    o.text(24, -70, 'STOP', 41, PAPER)
    robot(o.at(154, 78, .88), u*4, -1)


def lanes(o, u):
    o.box(-460, -134, 460, 134, ROAD, 0, 0)
    for y in (-134, 134): o.line([(-460,y), (460,y)], INK, 6)
    for y in (-45, 45):
        for x in range(-440, 441, 80): o.line([(x,y), (x+38,y)], PAPER, 5)
    for y, color, speed, gap in ((-90, ORANGE, 820, 290), (0, MINT, 520, 260), (90, LILAC, 1100, 330)):
        for k in range(3):
            c = o.at((k*gap + u*speed) % (3*gap) - 1.5*gap, y)
            c.box(-54, -29, 54, 29, color, 16)
            c.box(6, -21, 28, 21, INK, 6, 0)
            c.box(-40, -18, -27, 18, INK, 5, 0)
            for side in (-19, 19): c.oval(48, side, 5, 6, GOLD, w=2)


# Cooking

def pot(o, u):
    t = math.tau*u
    chef(o.at(-140, 46, .92), u, 1)
    p = o.at(66, 34)
    for k, x in enumerate((-56, 0, 56)):
        h = 36 + 7*math.sin(4*t + 2*k)
        p.poly([(x-20,122), (x-13,122-h*.55), (x,112-h), (x+13,122-h*.55), (x+20,122)], ORANGE, 3)
    p.box(-114, 120, 114, 136, INK, 6, 0)
    for x in (-66, -30):
        p.line([(x + 8*math.sin(2*t + y/17), y) for y in range(-46, -136, -9)], PAPER, 6)
    for k, (x, color) in enumerate(((-34, ORANGE), (4, RED), (38, MINT))):
        fall = (u*3 + k/3) % 1
        p.oval(x, -176 + 146*fall*fall, 15, 15, color, w=3)
    sway = 14*math.sin(4*t)
    for color, w in ((INK, 18), (WOOD, 10)): p.line([(46+sway,-10), (86+sway,-128)], color, w)
    for x in (-118, 118): p.box(x-18, 6, x+18, 26, INK, 8, 0)
    p.box(-96, -22, 96, 98, LILAC, 24)
    p.box(-106, -36, 106, -12, LILAC, 10)
    p.line([(-64,16), (-64,62)], PAPER, 7)


def spice(o, u):
    chef(o.at(-140, 46, .92), u, 1)
    b = o.at(72, 40)
    b.box(-38, 78, 38, 96, LILAC, 6)
    b.poly([(104*math.cos(k*math.pi/24), 92*math.sin(k*math.pi/24)) for k in range(25)], LILAC)
    b.oval(0, 0, 104, 25, ORANGE)
    for x, y, color in ((-46, 4, MINT), (30, -7, RED), (54, 7, MINT), (-12, -11, GOLD)): b.oval(x, y, 11, 6, color, w=2)
    for k in range(9):
        fall = (u*6 + k/9) % 1
        b.oval(-8 + 24*math.sin(k*2.4), -74 + 72*fall, 4, 4, CREAM, w=2)
    tilt = -2.55 + .16*math.sin(u*38)
    b.poly(turned([(-27,-24), (27,-24), (34,56), (-34,56)], tilt, 18, -124), PAPER)
    b.poly(turned([(-18,4), (18,4), (21,36), (-21,36)], tilt, 18, -124), MINT, 3)
    b.poly(turned([(-29,-46), (29,-46), (29,-22), (-29,-22)], tilt, 18, -124), STEEL)


def recipe(o, u):
    chef(o.at(146, 66, .88), u, -1)
    c = o.at(-58, 0)
    c.box(-120, -150, 120, 150, ORANGE, 16, 5)
    c.box(-120, -102, 120, 150, PAPER, 16, 5)
    c.text(0, -125, 'RECIPE', 25, style='mono')
    for k in range(4):
        y = -62 + k*55
        c.box(-98, y-18, -62, y+18, CREAM, 6)
        c.line([(-42,y-8), (90-26*(k % 2),y-8)], INK, 6)
        c.line([(-42,y+10), (44+20*(k % 2),y+10)], '#c6b99c', 5)
        if u > .08+k*.2: c.line(along([(-92,y), (-81,y+11), (-60,y-19)], ramp(u, .08+k*.2, .18+k*.2)), '#1f8a5b', 9)


def chop(o, u):
    slices, left, right = 8, -146, 112
    step = (right-left)/slices
    cut = ramp(u, .03, .95)*slices
    done = min(slices, int(cut))
    def half(x): return 14 + 26*(x-left)/(right-left)
    o.box(-212, 72, 212, 112, WOOD, 15)
    o.line([(-188,92), (-60,92)], '#a86d36', 4)
    o.line([(40,97), (150,97)], '#a86d36', 4)
    x0 = left + done*step
    if done < slices:
        top = 72 - 2*half(right)
        for a in (-.35, .1, .55):
            x, y = right + 74*math.cos(a), 72 - half(right) - 74*math.sin(a)
            o.poly(curve((right-6,72-half(right)), (right+20,y-22), (x-18,y-22), (x,y)) +
                   curve((x,y), (x-10,y+20), (right+24,y+20), (right-6,72-half(right))), MINT, 3)
        o.poly([(x0,72-2*half(x0)), (right-12,top), (right,top+16), (right,56), (right-12,72), (x0,72)], ORANGE)
        for x in range(round(x0)+26, right-16, 46): o.line([(x,72-1.5*half(x)), (x+14,72-1.5*half(x))], '#d96a2c', 4)
    for j in range(done):
        x = left + (j+.5)*step
        h = half(x)
        x -= 8*(done-j)
        o.oval(x, 72-h, 8+h*.45, h, ORANGE)
        o.oval(x-2, 72-h, (8+h*.45)*.5, h*.56, '#ffb27d', w=0)
    k = o.at(left + cut*step, 72 - (74*abs(math.sin(math.pi*cut)) if done < slices else 30))
    k.poly([(0,0), (-16,-34), (84,-140), (112,-116)], STEEL)
    k.line([(-9,-26), (90,-131)], CREAM, 4)
    for color, w in ((INK, 32), ('#8a4b2f', 22)): k.line([(98,-130), (150,-184)], color, w)


def oven(o, u):
    chef(o.at(-164, 72, .8), u, 1)
    c = o.at(44, 0)
    c.box(-120, -146, 134, 146, LILAC, 20, 5)
    c.box(-120, -146, 134, -86, PAPER, 20, 5)
    for x, sweep in ((-80, 2.2), (-22, 3.4)):
        c.oval(x, -116, 20, 20, ORANGE)
        a = -2.5 + sweep*ramp(u, .08, .55)
        c.line([(x,-116), (x+15*math.cos(a),-116+15*math.sin(a))], INK, 6)
    c.box(26, -134, 116, -98, INK, 8, 0)
    c.text(71, -116, f'{round(120+60*ramp(u,.08,.55))}°C', 22, MINT, 'mono')
    c.box(-90, -62, 104, 96, INK, 16, 0)
    c.box(-77, -49, 91, 83, '#ffbc64', 8, 0)
    rise = 26 + 52*ramp(u, .2, .9)
    c.box(-46, 68-rise, 60, 68, WOOD, 16)
    for x in (-24, 7, 38): c.line([(x-7,80-rise), (x+7,80-rise)], CREAM, 5)
    c.line([(-70,70), (84,70)], INK, 7)
    c.box(-72, 110, 86, 126, PAPER, 7)


def shelf(o, u):
    # Jars start mixed up, then hop into rows of the same kind.
    kinds, rows, used = (0,1,2,1,2,0,2,0,1), (-44,54,152), [0,0,0]
    for y in rows: o.box(-192, y, 192, y+15, WOOD, 4)
    for j, kind in enumerate(kinds):
        a = (120*(j % 3) - 120, rows[j//3])
        b = (120*used[kind] - 120, rows[kind])
        used[kind] += 1
        p = ramp(u, .12+j*.06, .28+j*.06)
        hop = 44*math.sin(math.pi*p) if a != b else 0
        c = o.at(a[0] + (b[0]-a[0])*p, a[1] + (b[1]-a[1])*p - hop)
        c.box(-30, -64, 30, 0, (ORANGE, MINT, LILAC)[kind], 12)
        c.box(-24, -80, 24, -62, PAPER, 5)
        c.box(-17, -46, 17, -20, CREAM, 3, 2)


# Everyday AI

def phone(o, u):
    robot(o.at(148, 88, .84), u*4, -1)
    c = o.at(-36, 0)
    c.box(-104, -168, 104, 168, INK, 32, 0)
    c.box(-91, -149, 91, 149, CREAM, 20, 0)
    c.box(-28, -161, 28, -155, ROAD, 3, 0)
    for k, (side, y, width, color) in enumerate(((1, -106, 110, MINT), (-1, -40, 126, '#ffbc64'), (1, 26, 88, MINT), (-1, 92, 118, LILAC))):
        p = ramp(u, .03+k*.19, .1+k*.19)
        if p < .1: continue
        b = c.at(side*(80-width/2), y, p)
        b.box(-width/2, -27, width/2, 27, color, 15)
        b.line([(18-width/2,-8), (width/2-18,-8)], INK, 5)
        b.line([(18-width/2,9), (width/2-40,9)], INK, 5)


def camera(o, u):
    # The phone finds a face, frames it and recognises it.
    robot(o.at(148, 88, .84), u*4, -1)
    c = o.at(-36, 0)
    c.box(-104, -168, 104, 168, INK, 32, 0)
    c.box(-91, -149, 91, 149, SKY, 20, 0)
    c.box(-28, -161, 28, -155, ROAD, 3, 0)
    c.poly([(-76,149), (-70,104), (-44,84), (44,84), (70,104), (76,149)], LILAC)
    c.box(-16, 44, 16, 92, '#ffbc64', 8)
    c.oval(0, -8, 54, 62, '#ffbc64')
    c.poly(curve((-55,-12), (-62,-96), (62,-96), (55,-12)) + curve((55,-12), (30,-46), (-6,-50), (-55,-12)), INK, 0)
    for x in (-20, 20): c.oval(x, -4, 5, 8, INK, w=0)
    c.line(curve((-24,24), (-10,40), (10,40), (24,24)), INK, 5)
    found = u > .62
    r = 84 - 8*ramp(u, .08, .4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.line([(sx*r,-10+sy*(r-24)), (sx*r,-10+sy*r), (sx*(r-24),-10+sy*r)], MINT if found else PAPER, 9)
    if .12 < u < .62:
        y = -10 + 66*math.sin(u*25)
        c.line([(-66,y), (66,y)], ORANGE, 5)
    if found:
        b = c.at(60, -112, .4 + .6*ramp(u, .62, .7))
        b.oval(0, 0, 27, 27, MINT)
        b.line([(-12,1), (-3,11), (13,-10)], INK, 7)


def chart(o, u):
    o.box(-200, -146, 200, 146, PAPER, 18, 5)
    o.line([(-164,-112), (-164,108), (170,108)], INK, 6)
    for k, h in enumerate((46, 82, 112, 146, 178)):
        grow = ramp(u, .03+k*.1, .18+k*.1)
        x = -122 + k*64
        if grow > .05: o.box(x-21, 108-h*grow, x+21, 108, (LILAC, MINT)[k % 2], 6)
    trail = along([(-146,78), (-92,32), (-30,8), (34,-32), (98,-66), (150,-104)], ramp(u, .15, .85))
    o.line(trail, INK, 12)
    o.line(trail, ORANGE, 7)
    o.oval(*trail[-1], 12, 12, ORANGE, w=3)
    if u > .85: star(o, 150, -104, 26*ramp(u, .85, .93), ORANGE, u)


def tree(o, u):
    spots = {'a': (0,-112), 'b': (-100,-6), 'c': (100,-6), 'd': (-152,108), 'e': (-50,108), 'f': (50,108), 'g': (152,108)}
    for a, b in ('ab', 'ac', 'bd', 'be', 'cf', 'cg'):
        o.line([spots[a], spots[b]], INK, 14)
        o.line([spots[a], spots[b]], PAPER, 6)
    trail = along([spots['a'], spots['c'], spots['f']], ramp(u, .1, .72))
    o.line(trail, ORANGE, 9)
    if .1 < u < .72: o.oval(*trail[-1], 14, 14, ORANGE, w=3)
    for k in 'abc':
        x, y = spots[k]
        o.poly([(x,y-46), (x+54,y), (x,y+46), (x-54,y)], LILAC)
        o.text(x, y, '?', 42)
    for k in 'defg': o.oval(*spots[k], 33, 33, ORANGE if k == 'f' and u > .72 else MINT)
    if u > .72: o.line(along([(34,108), (45,121), (67,94)], ramp(u, .72, .82)), INK, 8)


def idea(o, u):
    robot(o.at(-4, 74, 1.12), u*4)
    reach = 78 + 9*math.sin(u*25)
    for k in range(9):
        a = math.pi + k*math.pi/8
        o.line([(64*math.cos(a),-92+64*math.sin(a)), (reach*math.cos(a),-92+reach*math.sin(a))], GOLD, 7)
    o.box(-19, -56, 19, -26, STEEL, 6)
    o.line([(-19,-40), (19,-40)], INK, 3)
    o.oval(0, -92, 48, 48, GOLD)
    o.line([(-18,-88), (-9,-104), (0,-88), (9,-104), (18,-88)], INK, 4)


def word_card(o, u, term):
    # The opening frame is also the cover on the profile grid, so the word is complete from the start.
    robot(o.at(-104, -134 - 5*abs(math.sin(u*18)), .88), u*4, 1)
    c = o.at(0, 34, .96 + .04*ramp(u, 0, .06))
    c.box(-206, -86, 214, 126, INK, 22, 0)
    c.box(-212, -94, 208, 116, ORANGE, 22, 5)
    c.box(-212, -42, 208, 116, PAPER, 22, 5)
    c.text(-2, -67, 'WORD OF THE DAY', 25, style='mono')
    size, lines = fit(term, 'bold', 376, 3, 54, 24, 138)
    for n, line in enumerate(lines): c.text(-2, 37 + (n - (len(lines)-1)/2)*(size+5), line, size)
    star(c, 190, -100, 30, GOLD, u)


LESSON_ART = {'road': road, 'map': city_map, 'sign': signs, 'lanes': lanes, 'pot': pot, 'spice': spice, 'recipe': recipe,
              'chop': chop, 'oven': oven, 'shelf': shelf, 'phone': phone, 'camera': camera, 'chart': chart, 'tree': tree}
LESSON_VISUALS = (*LESSON_ART, *(x for x in VISUALS if x != 'collection'))


def lesson_visual(scene):
    choice = scene.get('visual')
    if choice in LESSON_VISUALS: return choice
    text = ' '.join(scene[k] for k in ('heading', 'body', 'narration')).lower()
    for motif, pattern in (('chop', r'chop|slic'), ('spice', r'spic|season|salt|tast|flavo'), ('recipe', r'recipe'),
                           ('oven', r'\boven|bak(e|ing)'), ('shelf', r'pantry|shelf|shelves|jar'), ('pot', r'cook|soup|dish|chef|kitchen'),
                           ('map', r'\bmap|route|gps|detour'), ('sign', r'\bsign|traffic light'), ('lanes', r'\blane|traffic'),
                           ('road', r'driv|\bcar\b|\broad\b'), ('camera', r'camera|photo|\bface'), ('phone', r'phone|chatbot|\bapp\b')):
        if re.search(pattern, text): return motif
    return choose_visual(scene)


def note_layer(text, label):
    # A card just above the captions: the plain meaning, and later the line to remember. Its right edge stays
    # clear of Instagram's buttons.
    size, rows = fit(text, CARD_FONT, 524, 3, 33, 22)
    height = 64 + len(rows)*(size+9)
    im = Image.new('RGBA', (W, height))
    o = Ink(ImageDraw.Draw(im), 0, 0)
    o.box(44, 20, 630, height-4, PAPER, 18)
    tab = face('mono', 18)
    o.box(64, 3, 92+tab.getlength(label), 37, ORANGE, 10, 3)
    o.text(78, 20, label, 18, style='mono', anchor='lm')
    for n, row in enumerate(rows): o.d.text((72, 48+n*(size+9)), row, font=face(CARD_FONT, size), fill=INK)
    return im


def lesson_scene(draw, script, i, u):
    # Scene 1 shows the word and scene 5 the idea. Scenes 3 and 5 leave room for their cards.
    scene = script['scenes'][i]
    x, y, zoom = (341, 549, .75) if i in (2, 4) else (341, 659, 1)
    if i == 0: word_card(Ink(draw, 338, 676, 1.16), u, script['term'])
    elif i == 4: idea(Ink(draw, x, y, 1.21*zoom), u)
    elif (motif := lesson_visual(scene)) in LESSON_ART: LESSON_ART[motif](Ink(draw, x, y, 1.21*zoom), u)
    else: topic_art(draw, {**scene, 'visual': motif}, u, x, y, zoom)
