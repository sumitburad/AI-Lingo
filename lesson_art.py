"""Illustrations for the lessons and news Reels: the word card, the endings, and the everyday worlds of the analogies
(driving, cooking, cricket, trains, the chai stall and exams)."""

import math
import re

from PIL import Image, ImageDraw

import board
from things import thing
from motion import (FONT_DIR, INK, LILAC, MINT, ORANGE, PAPER, RED, SKY, STAGE, VISUALS, W, Ink, choose_visual, clamp,
                    curve, face, ramp, robot, star, topic_art, wrap)

GOLD, STEEL, WOOD, ROAD, CREAM = '#ffd46b', '#d2d8c9', '#c98a4b', '#3a4f52', '#fff8e5'
TEA, GRASS, PITCH = '#b8692e', '#6fbf73', '#e8cf8f'
SKIN = ('#f1c19a', '#d9a066', '#b47549', '#8a5638')
HAIR = (INK, '#3b2a20', '#5a3825')
SHIRT = (SKY, MINT, LILAC, '#ffbc64', ORANGE, RED)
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


def person(o, u, seed=0, hat=None, arms='down', glance=0):
    # A friendly figure in the robot's flat style. Skin, hair and shirt change with the Reel's look and the seed.
    k = STAGE['look'].n + seed
    skin, hair, shirt = SKIN[k % len(SKIN)], HAIR[(k//2) % len(HAIR)], SHIRT[(k*5 + seed) % len(SHIRT)]
    bob = 3*math.sin(2*math.pi*u*4)
    for x in (-20, 20): o.line([(x,56), (x*1.1,104)], INK, 13)
    for x in (-20, 20): o.oval(x*1.1 + 6, 106, 15, 7, INK, w=0)
    if arms == 'up':
        for side in (-1, 1):
            o.line([(side*40,8), (side*62,-34), (side*58,-62)], INK, 15)
            o.line([(side*40,8), (side*62,-34), (side*58,-62)], skin, 9)
    o.box(-44, -8, 44, 64, shirt, 24)
    if arms == 'down':
        for side in (-1, 1): o.line([(side*42,6), (side*54,46)], INK, 15); o.line([(side*42,6), (side*54,46)], skin, 9)
    elif arms == 'front':
        o.line([(-40,10), (-8,34), (14,30)], INK, 15); o.line([(-40,10), (-8,34), (14,30)], skin, 9)
    o.box(-9, -22, 9, -4, skin, 4, 3)
    o.oval(0, -56+bob, 38, 40, skin)
    ex = 4*glance
    for x in (-13, 13): o.oval(x+ex, -56+bob, 4, 6, INK, w=0)
    o.line(curve((-13,-37+bob), (-5,-29+bob), (5,-29+bob), (13,-37+bob)), INK, 4)
    if hat is None or hat == 'chef':
        o.poly(curve((-39,-58+bob), (-44,-106+bob), (44,-106+bob), (39,-58+bob)) +
               curve((39,-58+bob), (24,-82+bob), (-10,-84+bob), (-39,-58+bob)), hair, 0)
    if hat == 'chef':
        for x, y in ((-26,-108), (24,-108), (-1,-122)): o.oval(x, y+bob, 24, 22, PAPER)
        o.box(-36, -106+bob, 36, -84+bob, PAPER, 6)
    elif hat == 'helmet':
        o.poly(curve((-44,-50+bob), (-48,-118+bob), (48,-118+bob), (44,-50+bob)) + [(44,-62+bob), (-44,-62+bob)], '#1d4e89')
        o.box(-46, -60+bob, 54, -52+bob, '#1d4e89', 3, 3)
        for x in (-24, -8, 8, 24): o.line([(x,-52+bob), (x,-18+bob)], STEEL, 3)
        o.line([(-30,-36+bob), (34,-36+bob)], STEEL, 3)
    elif hat == 'cap':
        o.poly(curve((-40,-60+bob), (-42,-104+bob), (42,-104+bob), (40,-60+bob)), RED)
        o.poly([(30,-66+bob), (72,-62+bob), (70,-54+bob), (30,-58+bob)], RED, 3)


def chef(o, u, glance=0):
    if STAGE.get('hide_people'): return
    if not STAGE['mascot']:
        person(o.at(0, -4, 1.04), u, 1, 'chef', 'front', glance)
        return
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
    # Without the robot beside them, the light and the sign move to the middle.
    o = o if STAGE['mascot'] else o.at(52, 0)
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
    c = o.at(-36 if STAGE['mascot'] else 0, 0)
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
    c = o.at(-36 if STAGE['mascot'] else 0, 0)
    c.box(-104, -168, 104, 168, INK, 32, 0)
    c.box(-91, -149, 91, 149, SKY, 20, 0)
    c.box(-28, -161, 28, -155, ROAD, 3, 0)
    skin = SKIN[STAGE['look'].n % len(SKIN)]
    c.poly([(-76,149), (-70,104), (-44,84), (44,84), (70,104), (76,149)], SHIRT[1 + STAGE['look'].n % (len(SHIRT)-1)])
    c.box(-16, 44, 16, 92, skin, 8)
    c.oval(0, -8, 54, 62, skin)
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


def trophy(o, u):
    # The robot lifts a cup: something worth keeping.
    lift = 10*ramp(u, .05, .3)
    robot(o.at(-4, 74, 1.12), u*4, 0)
    c = o.at(0, -96 - lift)
    c.box(-16, 46, 16, 70, WOOD, 4)
    c.box(-40, 66, 40, 84, WOOD, 6)
    c.poly(curve((-58,-44), (-58,24), (58,24), (58,-44)), GOLD)
    for side in (-1, 1): c.line(curve((side*56,-34), (side*92,-34), (side*88,10), (side*40,16)), INK, 9)
    c.box(-8, 20, 8, 48, GOLD, 3, 3)
    star(c, 0, -14, 22, ORANGE, u)
    for k in range(3):
        a = u*4 + k*2.1
        star(o, 120*math.cos(a), -150 + 50*math.sin(a), 9, PAPER, a)


def placard(o, u, term=''):
    # The robot holds up the word, so the last frame names it.
    robot(o.at(-4, 92, 1.04), u*4, 0)
    sway = .05*math.sin(u*10)
    o.line([(-60,-14), (-58,40)], INK, 8); o.line([(60,-14), (58,40)], INK, 8)
    board = [(-150,-150), (150,-150), (150,-14), (-150,-14)]
    o.poly([(x*math.cos(sway) - (y+82)*math.sin(sway), x*math.sin(sway) + (y+82)*math.cos(sway) - 82) for x, y in board], PAPER, 5)
    size, lines = fit(short_name(term) or 'AI', 'bold', 250, 2, 46, 22, 110)
    for n, line in enumerate(lines): o.text(0, -82 + (n - (len(lines)-1)/2)*(size+4), line, size)
    for k in range(2): star(o, -170 + 340*k, -170 + 18*math.sin(u*9 + k), 14, ORANGE, u + k)


def finale(o, u, kind):
    # Three more endings for the deep lessons, so the last picture comes round once in six lessons, not three.
    robot(o.at(-4, 74, 1.12), u*4, 0)
    lift = 16*ramp(u, .05, .35) + 3*math.sin(u*14)
    if kind == 3:
        thing(o, 'gradcap', -4, -74 - lift, 1.5, u)
    elif kind == 4:
        for side, name in ((-1, 'books'), (1, 'pencil')): thing(o, name, side*142, 28, 1.05, u)
        thing(o, 'star', -4, -86 - lift, .95, u)
    else:
        thing(o, 'rocket', 0, -92 - 1.6*lift, 1.2, u)
        for k in range(3): o.oval(-22 + 22*k, -22 + 6*math.sin(u*30 + k), 11, 9, PAPER)


def ending(o, u, term=''):
    # The last scene changes from Reel to Reel: a light bulb, a cup, or the word on a placard.
    kind = STAGE['look'].ending
    if kind == 1: trophy(o, u)
    elif kind >= 3: finale(o, u, kind)
    elif kind == 2: placard(o, u, term)
    else: idea(o, u)


def word_card(o, u, term):
    # The opening frame is also the cover on the profile grid, so the word is complete from the start.
    robot(o.at(-104, -134 - 5*abs(math.sin(u*18)), .88), u*4, 1)
    c = o.at(0, 34, .96 + .04*ramp(u, 0, .06))
    if not c.clay: c.box(-206, -86, 214, 126, INK, 22, 0)
    c.box(-212, -94, 208, 116, ORANGE, 22, 5)
    c.box(-212, -42, 208, 116, PAPER, 22, 5)
    c.text(-2, -67, 'WORD OF THE DAY', 25, style='mono')
    size, lines = fit(term, 'bold', 376, 3, 54, 24, 138)
    for n, line in enumerate(lines): c.text(-2, 37 + (n - (len(lines)-1)/2)*(size+5), line, size)
    star(c, 190, -100, 30, GOLD, u)


# Cricket

def cricket(o, u):
    # The ball comes down the pitch, the bat swings and the ball flies away.
    o.poly([(-250,132), (250,132), (170,40), (-170,40)], PITCH)
    o.line([(-150,64), (150,64)], PAPER, 5)
    for x in (128, 146, 164):
        o.box(x-4, -28, x+4, 64, CREAM, 2, 3)
    o.box(122, -36, 170, -28, CREAM, 2, 3)
    swing = ramp(u, .36, .48)
    hit = u > .44
    b = o.at(54, -8, .98)
    person(b, u, 2, 'helmet', 'none', -1)
    angle = -2.2 + 2.9*swing - .4*ramp(u, .5, .8)
    handle = (-30, 8)
    bat = [(-7,0), (7,0), (11,118), (-11,118)]
    b.poly([(handle[0] + x*math.cos(angle) - y*math.sin(angle), handle[1] + x*math.sin(angle) + y*math.cos(angle)) for x, y in bat], WOOD, 4)
    b.line([handle, (handle[0] - 28*math.sin(angle), handle[1] + 28*math.cos(angle))], INK, 11)
    for shoulder in ((-40,10), (34,12)):
        b.line([shoulder, handle], INK, 15); b.line([shoulder, handle], SKIN[(STAGE['look'].n + 2) % len(SKIN)], 9)
    if not hit:
        p = ramp(u, .02, .44)
        x, y = -260 + 300*p, -60 + 90*p - 70*math.sin(math.pi*p)
    else:
        p = ramp(u, .44, .9)
        x, y = 40 - 330*p, 30 - 290*p + 120*p*p
    if u < .92: o.oval(x, y, 14, 14, RED, w=3)
    if hit and u < .92: o.line([(x+14, y+10), (x+44, y+30)], PAPER, 4)
    if u > .84: star(o, -200, -190, 34*ramp(u, .84, .92), GOLD, u)


def score(o, u):
    # A match scoreboard whose win-predictor bar shifts ball by ball.
    o.box(-206, -150, 206, 150, INK, 20, 0)
    o.box(-192, -136, 192, 136, '#24363a', 14, 0)
    o.text(0, -104, 'WIN PREDICTOR', 26, PAPER, 'mono')
    share = .5 + .18*math.sin(u*7.5) + .08*ramp(u, .4, .9)
    left, right = -160, 160
    mid = left + (right-left)*share
    o.box(left, -54, mid, -6, MINT, 8, 0)
    o.box(mid, -54, right, -6, ORANGE, 8, 0)
    o.line([(mid,-64), (mid,4)], PAPER, 5)
    o.text(left+6, 30, 'TEAM A', 22, MINT, 'mono', 'lm')
    o.text(right-6, 30, 'TEAM B', 22, ORANGE, 'mono', 'rm')
    for k in range(6):
        lit = int(u*12) % 6 >= k
        o.oval(-100 + k*40, 92, 13, 13, GOLD if lit else '#3b5357', w=0)
    o.oval(150, 92, 16, 16, RED, w=3)
    o.line(curve((141,84), (147,92), (147,92), (141,100)), PAPER, 2)


# Trains

def train(o, u):
    # A train runs along its line; the poles and the platform sign slip past.
    gone = u*1100
    for j in range(5):
        x = (j*190 - gone*.45) % 950 - 475
        o.box(x-5, -150, x+5, 70, STEEL, 2, 3)
        o.line([(x-30,-140), (x+30,-140)], INK, 4)
    s = (260 - gone*.6) % 1300 - 650
    o.box(s-8, -40, s+8, 70, STEEL, 2, 3)
    o.box(s-80, -100, s+80, -44, GOLD, 8)
    o.text(s, -72, 'STATION', 24, INK, 'mono')
    o.box(-480, 94, 480, 112, ROAD, 0, 0)
    for j in range(14):
        x = (j*72 - gone) % 1008 - 504
        o.box(x-8, 90, x+8, 118, WOOD, 2, 0)
    for y in (94, 108): o.line([(-480,y), (480,y)], STEEL, 5)
    bob = 2*math.sin(u*90)
    for k, color in enumerate((ORANGE, SKY, SKY)):
        c = o.at(110 - k*176, 36 + bob)
        if k == 0:
            c.poly([(-80,-76), (40,-76), (86,-20), (86,48), (-80,48)], color)
            c.box(-60, -58, 2, -16, INK, 8, 0)
            c.box(-54, -52, -4, -22, MINT, 6, 0)
            c.oval(70, 18, 10, 10, GOLD, w=3)
        else:
            c.box(-84, -76, 84, 48, color, 14)
            for wx in (-56, -8, 40): c.box(wx-18, -56, wx+18, -18, INK, 6, 0)
            c.line([(-84,6), (84,6)], RED, 6)
        for wx in (-50, 50):
            c.oval(wx, 54, 18, 18, INK, w=0)
            c.oval(wx, 54, 7, 7, STEEL, w=0)
        if k: o.line([(110 - k*176 + 84, 36+bob), (110 - (k-1)*176 - 84, 36+bob)], INK, 6)


# The chai stall

def chai(o, u):
    # The kettle pours into one glass after another, and steam rises from the full ones.
    o.box(-230, 92, 230, 160, RED, 10)
    o.box(-246, 92, 246, 112, WOOD, 6)
    o.text(0, 138, 'CHAI', 30, PAPER, 'mono')
    glasses = (-120, 0, 120)
    for k, x in enumerate(glasses):
        level = ramp(u, .08 + k*.28, .28 + k*.28)
        o.poly([(x-34,4), (x+34,4), (x+26,92), (x-26,92)], CREAM, 4)
        if level > .02:
            top = 88 - 80*level
            o.poly([(x-26 - 8*(88-top)/88, top), (x+26 + 8*(88-top)/88, top), (x+26,88), (x-26,88)], TEA, 0)
            o.line([(x-30,4), (x-26,92)], INK, 4); o.line([(x+30,4), (x+26,92)], INK, 4)
        if level > .9:
            for j in range(2):
                rise = (u*2.2 + j*.5 + k*.3) % 1
                o.line([(x - 10 + 16*j + 7*math.sin(rise*9 + j + step), -8 - 70*rise + 8*step) for step in range(4)], PAPER, 4)
    k = min(2, int(clamp(u - .04)/.28))
    pour = .1 < (u - .04 - k*.28)/.28 < .9 and u < .9
    x = glasses[k] - 40
    tilt = -.55 if pour else -.1
    c = o.at(x, -96)
    body = [(-46,-44), (46,-44), (54,40), (-54,40)]
    def tip(points): return [(px*math.cos(tilt) - py*math.sin(tilt), px*math.sin(tilt) + py*math.cos(tilt)) for px, py in points]
    c.poly(tip([(-14,-64), (14,-64), (18,-44), (-18,-44)]), STEEL)
    c.poly(tip(body), STEEL)
    c.poly(tip([(46,0), (98,-38), (104,-30), (52,22)]), STEEL)
    c.line(tip([(-54,-24), (-82,-4), (-56,28)]), INK, 9)
    if pour:
        sx, sy = tip([(102,-34)])[0]
        o.line([(x+sx, -96+sy), (x+sx+4, -96+sy+30), (glasses[k], 40)], TEA, 7)


# School and exams

def exam(o, u):
    # An exam paper: each answer gets its tick while the clock keeps time.
    o.box(-230, 112, 230, 140, WOOD, 8)
    paper = o.at(-30, -6)
    paper.poly([(-140,-150), (130,-160), (146,112), (-128,122)], PAPER)
    paper.text(-4, -122, 'EXAM', 28, INK, 'mono')
    for k in range(4):
        y = -70 + k*50
        paper.box(-112, y-14, -84, y+14, CREAM, 4, 3)
        paper.line([(-68,y-4), (92-18*(k % 2),y-6)], INK, 5)
        paper.line([(-68,y+12), (40+22*(k % 2),y+10)], '#c6b99c', 4)
        t = ramp(u, .1 + k*.2, .2 + k*.2)
        if t: paper.line(along([(-106,y), (-98,y+9), (-80,y-16)], t), '#1f8a5b', 7)
    k = min(3, int(clamp(u - .06)/.2))
    px, py = -64, -70 + k*50 - 12*abs(math.sin(u*30))
    pen = paper.at(px, py)
    pen.poly([(0,0), (10,-12), (64,-66), (54,-76), (0,-22), (-10,-10)], GOLD, 4)
    pen.poly([(0,0), (-10,-10), (-4,4)], INK, 0)
    c = o.at(170, -150, .9)
    c.oval(0, 0, 52, 52, PAPER, w=6)
    for k in range(12):
        a = k*math.pi/6
        c.line([(42*math.cos(a), 42*math.sin(a)), (48*math.cos(a), 48*math.sin(a))], INK, 3)
    a = -math.pi/2 + u*math.tau
    c.line([(0,0), (34*math.cos(a), 34*math.sin(a))], RED, 5)
    c.line([(0,0), (22*math.cos(a/12 - 1), 22*math.sin(a/12 - 1))], INK, 7)
    c.oval(0, 0, 6, 6, INK, w=0)


def note_layer(text, label, clay=False):
    # A card just above the captions: the plain meaning, and later the line to remember. Its right edge stays
    # clear of Instagram's buttons. In clay it is a slab of cream clay with the words pressed into it.
    size, rows = fit(text, CARD_FONT, 524, 3, 33, 22)
    height = 64 + len(rows)*(size+9)
    im = Image.new('RGBA', (W, height + (14 if clay else 0)))
    if clay:
        from clay import Clay
        d = Clay(im, far=(4, 7, 5., .35))
    else:
        d = ImageDraw.Draw(im)
    o = Ink(d, 0, 0)
    o.box(44, 20, 630, height-4, PAPER, 18)
    tab = face('mono', 18)
    o.box(64, 3, 92+tab.getlength(label), 37, ORANGE, 10, 3)
    o.text(78, 20, label, 18, style='mono', anchor='lm')
    for n, row in enumerate(rows): o.d.text((72, 48+n*(size+9)), row, font=face(CARD_FONT, size), fill=INK)
    if clay: d.flush()
    return im


LESSON_ART = {'road': road, 'map': city_map, 'sign': signs, 'lanes': lanes, 'pot': pot, 'spice': spice, 'recipe': recipe,
              'chop': chop, 'oven': oven, 'shelf': shelf, 'cricket': cricket, 'score': score, 'train': train, 'chai': chai,
              'exam': exam, 'phone': phone, 'camera': camera, 'chart': chart, 'tree': tree}
LESSON_VISUALS = (*LESSON_ART, *(x for x in VISUALS if x != 'collection'))
# Keywords that pick a lesson picture when a script names none or an unknown one. Words that also mean something in
# AI, such as "train" a model or "test" it, are left out.
MOTIFS = (('cricket', r'cricket|batter|batsman|bowler|wicket'), ('score', r'scoreboard|win predictor'),
          ('train', r'railway|train station|\btrain journey'), ('chai', r'\bchai\b|\bcup of tea\b|kettle|tea stall'),
          ('exam', r'\bexams?\b|question paper'),
          ('chop', r'chop|slic'), ('spice', r'spic|season|salt|tast|flavo'), ('recipe', r'recipe'),
          ('oven', r'\boven|bak(e|ing)'), ('shelf', r'pantry|shelf|shelves|jar'), ('pot', r'cook|soup|dish|chef|kitchen'),
          ('map', r'\bmap|route|gps|detour'), ('sign', r'\bsign|traffic light'), ('lanes', r'\blane|traffic'),
          ('road', r'driv|\bcar\b|\broad\b'), ('camera', r'camera|photo|\bface'), ('phone', r'phone|chatbot|\bapp\b'))


def text_of(scene):
    return ' '.join(str(scene.get(k, '')) for k in ('heading', 'body', 'narration')).lower()


def lesson_visual(scene):
    choice = scene.get('visual')
    if built := board.clean(choice): return built
    if choice in LESSON_VISUALS: return choice
    text = text_of(scene)
    for motif, pattern in MOTIFS:
        if re.search(pattern, text): return motif
    return choose_visual(scene)


def news_visual(scene):
    # News may name any picture. An unknown name falls back to the news ideas, as before, not to the lesson worlds.
    choice = scene.get('visual')
    if built := board.clean(choice): return built
    if isinstance(choice, str) and (choice in LESSON_ART or choice in VISUALS): return choice
    return choose_visual(scene)


def picture(draw, scene, u, x=341, y=659, zoom=1, news=False):
    # One scene's picture, from the lesson worlds or the news ideas, wherever the script asks for it.
    motif = news_visual(scene) if news else lesson_visual(scene)
    if isinstance(motif, dict): return board.draw(Ink(draw, x, y, 1.21*zoom), motif, u)
    if motif in LESSON_ART: LESSON_ART[motif](Ink(draw, x, y, 1.21*zoom), u)
    else: topic_art(draw, {**scene, 'visual': motif}, u, x, y, zoom)


def scene_pictures(script):
    # The pictures a Reel shows before its ending, recorded so the next lessons can choose others.
    return [board.name_of(v) if isinstance(v, dict) else v for v in shown(script)]


def shown(script):
    scenes = [s for s in script.get('scenes') or [] if isinstance(s, dict)]
    if scenes and scenes[-1].get('checklist') and script.get('kind') != 'lesson': scenes = scenes[:-1] + [None]
    if script.get('kind') == 'lesson':
        return [lesson_visual(s) for k, s in enumerate(scenes[:-1]) if k or s.get('visual')] + \
               [v for k in range(len(scenes)) if (v := second_picture(script, k))]
    return [news_visual(s) for s in scenes if s] + [v for k in range(len(scenes)) if (v := second_picture(script, k))]


def two_openings(scene):
    # A ringing phone may give way to a second picture inside the hook; every other opening keeps its one picture.
    import extras
    v = scene.get('visual')
    return extras.on('reach') and isinstance(v, dict) and v.get('show') in ('call', 'screen') and bool(scene.get('visual2'))


def second_picture(script, i):
    # With the pictures extra (extras.py), scenes 2 to 4 change picture halfway to the one the script names in
    # "visual2", so something new shows every two or three seconds. None when the scene keeps one picture.
    import extras
    scenes = script.get('scenes') or []
    lesson = script.get('kind') == 'lesson'
    if not (extras.on('pictures') and lesson or extras.on('deep')) or not (0 < i or two_openings(scenes[0])) or i >= len(scenes) - 1: return None
    second = scenes[i].get('visual2')
    first = lesson_visual(scenes[i]) if lesson else news_visual(scenes[i])
    if built := board.clean(second): return built if built != first else None
    if isinstance(second, str) and second in LESSON_VISUALS and second != first: return second
    return None


def closing(draw, script, i, u):
    # With the reach extra the last scene is a checklist beside the robot instead of an ending of its own.
    words = script['scenes'][i].get('checklist') if i == len(script['scenes']) - 1 else None
    if not words or STAGE.get('heard') is None: return False
    words = [str(x) for x in words][:3]
    if max(map(len, words)) > 14 or script.get('kind') != 'lesson':
        # Longer rows take the whole width, and so do a news Reel's, whose close framing would cut the robot in half.
        board.big_checklist(Ink(draw, 341, 600, 1.2), u, words)
        return True
    board.checklist(Ink(draw, 418, 600, 1.12), u, words)
    robot(Ink(draw, 118, 720, .98), u*4, 1)
    return True


def news_scene(draw, script, i, u):
    # News with the board: the robot presents from the left in the first and last scenes, and the middle scenes change
    # picture halfway, as in lessons.
    scene, second = script['scenes'][i], second_picture(script, i)
    turn = STAGE.get('turns', {}).get(i, .5)  # Where the second picture takes over, as a share of the scene.
    STAGE['scene'] = 2*i + (second is not None and u >= turn)
    if closing(draw, script, i, u): return
    if STAGE['mascot'] and isinstance(news_visual(scene), dict) and not (i == 0 and STAGE.get('wrong')):
        picture(draw, scene, u, 448, 640, .76, news=True)
        robot(Ink(draw, 142, 730, 1.04), u*4, 1)
    else:
        late = second and u >= turn
        shows = {**scene, 'visual': second} if late else scene
        y, zoom = (604, .97) if i == 0 and STAGE.get('wrong') else (628, .95) if isinstance(news_visual(shows), dict) else (659, 1)
        if STAGE.get('heard') is not None and i and isinstance(news_visual(shows), dict): y, zoom = 606, .92  # Labels stay clear of a two-line caption.
        picture(draw, shows, (u - turn)/(1 - turn) if late else u/turn if second else u, 341, y, zoom, news=True)


def lesson_scene(draw, script, i, u):
    # Scene 1 opens on the hook's picture (older lessons on the word card), and the last scene is the ending.
    # Scenes 3 and 5 leave room for their cards.
    scene, last = script['scenes'][i], len(script['scenes']) - 1
    x, y, zoom = (341, 527, .72) if i == 2 else (341, 549, .75) if i == last else (341, 659, 1)
    second = second_picture(script, i)
    turn = STAGE.get('turns', {}).get(i, .5)
    STAGE['scene'] = 2*i + (second is not None and u >= turn)
    if closing(draw, script, i, u): return
    if i == 0 and isinstance(lesson_visual(scene) if scene.get('visual') else None, dict):
        # The learner asks from the left; the board stands to the right.
        x, y, zoom = (424, 610, .82) if STAGE.get('wrong') else (436, 640, .8)
    elif isinstance(second if second and u >= turn else lesson_visual(scene), dict):
        # Boards carry labels at the bottom, so they sit a little higher, clear of the card and the captions.
        y, zoom = (502, .7) if i == 2 else (y, zoom) if i == last else (628, .95)
    if i == 0 and not scene.get('visual'): word_card(Ink(draw, 338, 676, 1.16), u, script['term'])
    elif i == last: ending(Ink(draw, x, y, 1.21*zoom), u, script['term'])
    elif second and u >= turn: picture(draw, {**scene, 'visual': second}, (u - turn)/(1 - turn), x, y, zoom)
    elif second: picture(draw, scene, u/turn, x, y, zoom)
    else: picture(draw, scene, u, x, y, zoom)
