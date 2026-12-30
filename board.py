"""The teacher's board: pictures built for the line being said, and the memory that keeps them from repeating.

The older pictures (a phone, a shelf of jars, a book) were about two dozen fixed drawings, so they came round every few
days whatever the lesson. Here a script asks for a layout and the things in it, such as
{"show": "space", "items": ["chai", "coffee", "bat"], "labels": ["chai", "coffee", "bat"]}, and the picture is put
together from the models in things.py. Twenty layouts and about ninety things make far more pictures than the channel
will ever need, and each one shows what its line says.

freshen() then makes sure of it: no layout twice in one Reel, no opening like a recent one, no picture that was on
screen in the last weeks, and an old fixed drawing only after a long rest. A picture that would repeat is swapped for
another layout that says the same kind of thing with the same items, so nothing has to be asked of a model again."""

import math
import re

from motion import INK, LILAC, MINT, ORANGE, PAPER, RED, SKY, STAGE, clamp, curve, face, lens, ramp, star
from things import CREAM, GOLD, GREY, LEAF, STEEL, WOOD, arc, known, named, thing

FELT = ('#2c4060', '#3a2942', '#22392b', '#47242f', '#203b38', '#5b3a2a')
SHADES = (SKY, MINT, LILAC, '#ffbc64', '#f4a7c4', '#a9d18e')


def shade(k):
    return SHADES[(k + STAGE['look'].n) % len(SHADES)]


def felt():
    # The dark panel behind a diagram: another colour from the scene's wall, changing with the Reel.
    return FELT[(STAGE['look'].n*5 + STAGE.get('scene', 0)) % len(FELT)]


def side():
    # Half of the Reels are laid out the other way round.
    return -1 if (STAGE['look'].n + STAGE.get('scene', 0)) % 2 else 1


def heard(text):
    # With the reach extra a label waits until its word is said, and only the newest stay (reach.visible).
    now = STAGE.get('heard')
    return bool(text) and (now is None or str(text) in now)


def boxed(o, x, y, w, h, text):
    # Where each small text stands, for the check that none overlap (reach.clashes).
    if STAGE.get('boxes') is not None: STAGE['boxes'].append((o.x + (x - w)*o.s, o.y + (y - h)*o.s, o.x + (x + w)*o.s, o.y + (y + h)*o.s, str(text)))


def tag(o, x, y, text, color=PAPER, size=25, most=190):
    if not heard(text): return
    text = str(text)
    f = face('bold', 100)
    # `most` is the whole label's width, edges included, so neighbours never touch.
    fits = min(size, (most - 22)/max(1, f.getlength(text)/100))
    if fits < min(size, 19) and ' ' in text:
        # Too small to read on one line: two lines, split where they come out most even.
        words = text.split()
        rows = min(((' '.join(words[:k]), ' '.join(words[k:])) for k in range(1, len(words))), key=lambda r: max(map(f.getlength, r)))
        size = min(size, 21, (most - 22)/(max(map(f.getlength, rows))/100))
        w = max(map(f.getlength, rows))*size/200 + 11; y += size*.35
        # Room above and below: in 3D the letters stand in front of the plate and seem lower than drawn.
        boxed(o, x, y, w, size*1.42, text)
        o.box(x - w, y - size*1.42, x + w, y + size*1.42, color, 9, 3)
        o.text(x, y - size*.64, rows[0], size); o.text(x, y + size*.46, rows[1], size)
        return
    size = fits
    w = f.getlength(text)*size/200 + 11
    boxed(o, x, y, w, size*.78, text)
    o.box(x - w, y - size*.78, x + w, y + size*.78, color, 9, 3)
    o.text(x, y, text, size)


def arrow(o, a, b, color=PAPER, w=8, p=1.):
    if p <= .02: return
    x, y = a[0] + (b[0] - a[0])*p, a[1] + (b[1] - a[1])*p
    o.line([a, (x, y)], color, w)
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    o.poly([(x + 13*math.cos(t), y + 13*math.sin(t))] +
           [(x + 15*math.cos(t + s*2.3), y + 15*math.sin(t + s*2.3)) for s in (-1, 1)], color, 0)


def pick(seq, k, other=''):
    return seq[k] if k < len(seq) else other


# The layouts. Each draws in a box of about 420 by 300 around (0, 0); u runs from 0 to 1 over the picture's time, and
# the picture is already readable at u = 0.

def close(o, u, it, la):
    # A map of meaning: every item but the last ends up close together, the last one far away.
    s = side()
    o.box(-206, -150, 206, 150, felt(), 20, 0)
    for k in range(1, 4): o.line([(-190, -150 + 75*k), (190, -150 + 75*k)], '#7f959b', 5)
    for k in range(1, 5): o.line([(-206 + 82*k, -136), (-206 + 82*k, 136)], '#7f959b', 5)
    group, far = it[:-1][:3], it[-1]
    p = ramp(u, .08, .55)
    spots = [(-146, -74), (-32, -92), (-90, 36)][:len(group)]
    start = [(-150, 90), (20, -100), (130, 20)]
    if p > .9: o.oval(s*-90, -32, 112, 108, None, GOLD, 6)
    for k, name in enumerate(group):
        x, y = (start[k][j]*(1 - p) + spots[k][j]*p for j in (0, 1))
        thing(o, name, s*x, y, .68, u); tag(o, s*x, y + 50, pick(la, k), size=23, most=94)
    x, y = 120, 60 - 100*(1 - p)
    thing(o, far, s*x, y, .74, u); tag(o, s*x, y + 52, pick(la, len(it) - 1), shade(3), 24, 130)


def sort(o, u, it, la):
    # Things drop into two boxes: the first half of the items on the left, the rest on the right.
    half = max(1, (len(it) + 1)//2)
    same = next((k for k, x in enumerate(it) if x != it[0]), 0)
    if same > half: half = same  # Three teas and a coffee: all the tea goes in one box.
    for k, name in enumerate(it[:6]):
        left = k < half
        slot, room = (k, half) if left else (k - half, max(1, len(it[:6]) - half))
        p = ramp(u, .06 + .12*k, .28 + .12*k)
        x0, x1 = -170 + 68*k, (-104 if left else 104) + (slot - (room - 1)/2)*58
        thing(o, name, x0 + (x1 - x0)*p, -108 + 138*p - 30*math.sin(math.pi*p), .56, u)
    for s, k in ((-1, 0), (1, 1)):
        o.box(s*104 - 92, 52, s*104 + 92, 146, shade(k), 14)
        tag(o, s*104, 100, pick(la, k), size=27, most=160)


def steps(o, u, it, la):
    # One thing leads to the next.
    n = min(3, len(it)); gap = 142 if n == 3 else 200
    xs = [(k - (n - 1)/2)*gap for k in range(n)]
    lift = [26, -8, -42] if side() > 0 else [-6, -6, -6]
    for k in range(n - 1): arrow(o, (xs[k] + 58, lift[k] - 6), (xs[k + 1] - 66, lift[k + 1] - 6), RED if k == n - 2 and STAGE.get('wrong') and STAGE.get('scene') == 0 else GOLD, 9, ramp(u, .1 + .3*k, .35 + .3*k))
    for k in range(n):
        on = 1 if k == 0 else .55 + .45*ramp(u, .3*k, .15 + .3*k)
        o.box(xs[k] - 58, lift[k] - 64, xs[k] + 58, lift[k] + 60, shade(k), 18)
        thing(o, it[k], xs[k], lift[k] - 4, .88*on, u)
        tag(o, xs[k], lift[k] + 92, pick(la, k), size=23, most=gap - 20)


def versus(o, u, it, la):
    # Two things side by side, to compare.
    for s, k in ((-1, 0), (1, 1)):
        y = 6*math.sin(u*9 + 2*k)
        o.box(s*106 - 92, -128, s*106 + 92, 96, shade(k), 22)
        thing(o, pick(it, k, it[0]), s*106, -20 + y, 1.34, u)
        tag(o, s*106, 124, pick(la, k), size=27, most=172)
    o.oval(0, -20, 30, 30, INK if not o.clay else GREY, w=0); o.text(0, -20, 'vs', 25, PAPER)


def funnel(o, u, it, la):
    # Many things go in, one comes out.
    out, into = it[-1], it[:-1] or it
    o.poly([(-150, -44), (150, -44), (34, 50), (34, 82), (-34, 82), (-34, 50)], shade(1))
    o.box(-160, -58, 160, -38, STEEL, 8)
    for k in range(5):
        fall = (u*1.5 + k*.2) % 1
        if fall < .8: thing(o, into[k % len(into)], -116 + 58*k + (116 - 58*k)*fall*.45, -128 + 74*fall, .5*(1 - .35*fall), u)
    p = ramp(u, .25, .6)
    thing(o, out, side()*96*p, 112 + 2*math.sin(u*12), .4 + .42*p, u)
    tag(o, side()*-112, 116, pick(la, 0), size=24, most=158)


def numbers(o, u, it, la):
    # A thing becomes a row of numbers; two alike get rows that look alike.
    rows = min(2, len(it))
    seed = STAGE['look'].n + STAGE.get('scene', 0)
    for r in range(rows):
        y = 0 if rows == 1 else -72 + 144*r
        thing(o, it[r], -160, y - 8, .92 if rows == 1 else .8, u)
        tag(o, -160, y + 54, pick(la, r), size=21, most=92)
        arrow(o, (-108, y), (-88, y), GOLD, 8)
        for c in range(4):
            base = ((seed*7 + c*37) % 17 - 8)/10
            near = base + (.1 if (c + r) % 2 else 0)*(r > 0)
            p = ramp(u, .04 + .09*c + .12*r, .16 + .09*c + .12*r)
            settle = near if p >= 1 else ((c*31 + int(u*40)*13 + r*7) % 19 - 9)/10
            x = -34 + 66*c
            o.box(x - 30, y - 32, x + 30, y + 32, shade(c), 9)
            o.text(x, y, f'{settle or 0:.1f}'.replace('-0.0', '0.0'), 22)


def bars(o, u, it, la):
    # How likely, or how much: the first item gets the tallest bar.
    n = min(4, len(it)); heights = (128, 74, 46, 28)
    o.box(-196, 74, 196, 88, WOOD, 5)
    for k in range(n):
        x = (k - (n - 1)/2)*(102 if n > 3 else 128)
        h = heights[k]*(.25 + .75*ramp(u, .05 + .08*k, .4 + .08*k))
        o.box(x - 32, 74 - h, x + 32, 74, ORANGE if k == 0 else shade(k), 8)
        thing(o, it[k], x, 34 - h, .6, u)
        tag(o, x, 112, pick(la, k), size=21, most=96)


def loop(o, u, it, la):
    # Round and round: each step feeds the next, and the ball keeps moving.
    n = min(4, max(2, len(it))); r = 98
    o.oval(0, -6, r, r, None, shade(1), 12)
    spin = -math.pi/2 + side()*u*math.tau*1.5
    o.oval(r*math.cos(spin), -6 + r*math.sin(spin), 15, 15, ORANGE)
    for k in range(n):
        a = -math.pi/2 + side()*k*math.tau/n
        x, y = 1.28*r*math.cos(a), -6 + r*math.sin(a)
        o.oval(x, y, 46, 46, shade(k + 2)); thing(o, pick(it, k, it[0]), x, y, .62, u)
        tag(o, x + (58 if x > 20 else -58 if x < -20 else 0), y + (50 if abs(x) > 20 else -58 if y < 0 else 58), pick(la, k), size=20, most=118)


def grid(o, u, it, la):
    # A tray of the same thing with a few odd ones, which get found.
    odd = {2, 9} if side() > 0 else {5, 11}
    o.box(-196, -142, 196, 104, felt(), 18, 0)
    for k in range(12):
        x, y = -141 + 94*(k % 4), -98 + 79*(k//4)
        thing(o, pick(it, 1, it[0]) if k in odd else it[0], x, y, .58, u)
        if k in odd and u > .4: o.oval(x, y, 40*(1.5 - .5*ramp(u, .4, .55)), 38*(1.5 - .5*ramp(u, .4, .55)), None, ORANGE, 7)
    tag(o, 0, 128, pick(la, 0), size=25, most=300)


def layers(o, u, it, la):
    # Layer on layer: something simple goes in at the bottom, something finished comes out on top.
    p = clamp(u*1.15)
    for k in range(3):
        y = 60 - 62*k; lit = abs(p*3.4 - .5 - k) < .6
        o.poly([(-150 + 18*k, y + 22), (150 - 18*k, y + 22), (128 - 18*k, y - 22), (-128 + 18*k, y - 22)], GOLD if lit else shade(k))
        if heard(pick(la, k)): o.text(0, y, la[k], 23)
    y = 132 - 250*p
    thing(o, it[0] if p < .82 else it[-1], side()*(172 - 172*ramp(p, .82, .95)), y if p < .82 else -118, .58 + .22*ramp(p, .82, 1), u)


def target(o, u, it, la):
    # Each try lands nearer the middle.
    for r, c in ((132, RED), (98, PAPER), (64, RED), (30, GOLD)): o.oval(-side()*44, -10, r, r, c, w=3)
    for k, (dx, dy) in enumerate(((-112, -62), (70, -74), (-52, 40), (26, 14), (0, 0))):
        if u < .02 + .19*k and k: break
        x, y = -side()*44 + dx, -10 + dy
        thing(o, it[0], x, y, .42 if k < 4 else .6, u)
    tag(o, side()*142, -92, pick(la, 0), size=22, most=122); tag(o, side()*142, 74, pick(la, 1), shade(1), 22, 122)


def hill(o, u, it, la):
    # Rolling downhill to the lowest point: the error shrinks step by step.
    s = side()
    def ground(x): return 86 - 176*((x - 60)/250)**2*1.1 + 16*math.sin(x/34)
    pts = [(x, ground(x)) for x in range(-200, 201, 10)]
    o.poly([(s*x, y) for x, y in pts] + [(s*200, 132), (-s*200, 132)], shade(1))
    p = 1 - (1 - clamp(u*1.2))**2
    x = -184 + 246*p; y = ground(x) - 34
    thing(o, it[0], s*x, y, .66, u)
    o.line([(s*62, 92), (s*62, 34)], STEEL, 5); o.poly([(s*62, 34), (s*62, 60), (s*96, 47)], ORANGE, 2)
    tag(o, -s*104, -122 if u < .5 else 112, pick(la, 0), size=22, most=170); tag(o, s*110, 112, pick(la, 1), GOLD, 22, 150)


def lens_view(o, u, it, la):
    # One thing under the magnifier, and what stands out about it.
    s = side()
    thing(o, it[0], -s*86, 0, 2.05, u)
    a = u*5
    lens(o.at(-s*86 + 44*math.cos(a), -10 + 40*math.sin(a), .8))
    for k in range(min(3, len(la))):
        p = ramp(u, .06 + .24*k, .2 + .24*k)
        y = -92 + 86*k
        if STAGE.get('heard') is not None: p = 1 if heard(la[k]) else 0
        if p > .05 or k == 0 and STAGE.get('heard') is None:
            o.line([(-s*20, y*.6), (s*48, y)], GOLD, 6); tag(o, s*122, y, la[k], shade(k), 25*max(p, .6), 150)


def line(o, u, it, la):
    # From less to more, or from then to now.
    n = min(4, len(it)); s = 1  # Always read from left to right.
    o.line([(-190, 58), (190, 58)], PAPER, 11)
    for k in range(n):
        x = s*(-150 + 300*k/max(1, n - 1)); on = u >= k/n - .02
        o.oval(x, 58, 14, 14, ORANGE if on else STEEL)
        thing(o, it[k], x, -28 - 14*(k if s > 0 else 0)*.6, .62 + .16*k, u)
        tag(o, x, 100, pick(la, k), size=21, most=370/n)
    x = s*(-150 + 300*clamp(u*1.05)); o.poly([(x - 14, 34), (x + 14, 34), (x, 52)], RED, 2)


def scale(o, u, it, la):
    # A balance: the first item weighs more, and the beam tips.
    a = -.26*ramp(u, .1, .5) + .04*math.sin(u*16)*(1 - u)
    o.poly([(-34, 132), (0, -70), (34, 132)], shade(2))
    ends = [(k*150*math.cos(a), -76 + k*150*math.sin(a)) for k in (-1, 1)]
    o.line(ends, WOOD, 14); o.oval(0, -76, 13, 13, GOLD)
    for k, (x, y) in enumerate(ends):
        o.line([(x - 50, y + 96), (x, y), (x + 50, y + 96)], PAPER, 4)
        thing(o, pick(it, k, it[0]), x, y + 58, .82, u)
        o.box(x - 58, y + 92, x + 58, y + 108, STEEL, 8); tag(o, x, y + 134, pick(la, k), size=22, most=128)


def bridge(o, u, it, la):
    # What is known on one side is carried across to the other, from left to right.
    s = 1
    for k in (-1, 1): o.box(k*150 - 62, 48, k*150 + 62, 140, shade(k + 1), 12)
    top = curve((-108, 50), (-60, -26), (60, -26), (108, 50))
    o.line(top, WOOD, 15)
    for x, y in top[3::4]: o.line([(x, y), (x, 58)], WOOD, 5)
    thing(o, it[0], -s*150, -2, .98, u); thing(o, it[-1], s*150, -2, .98, u)
    x, y = top[round(clamp(u*1.1)*(len(top) - 1))]
    star(o, s*x, y - 28, 24, GOLD, u*5)
    tag(o, -s*150, 96, pick(la, 0), size=23, most=112); tag(o, s*150, 96, pick(la, 1), size=23, most=112)


def heap(o, u, it, la):
    # A handful against a heap.
    s = side(); name, other = it[0], it[-1]
    for k in range(3): thing(o, name, -s*(168 - 48*k), 36, .5, u)
    n = 1 + int(9*ramp(u, .05, .7)); spots = [(-1.5, 0), (-.5, 0), (.5, 0), (1.5, 0), (-1, 1), (0, 1), (1, 1), (-.5, 2), (.5, 2), (0, 3)]
    for x, y in spots[:max(4, n)]: thing(o, other, s*104 + 47*x, 36 - 46*y, .52, u)
    o.box(-204, 62, 204, 78, WOOD, 6)
    tag(o, -s*122, 108, pick(la, 0), size=24, most=150); tag(o, s*104, 108, pick(la, 1), GOLD, 24, 190)


def blank(o, u, it, la):
    # A sentence with one word covered, which is then worked out. The labels are the words; the last is the hidden one.
    words = [str(x) for x in la][:5] or ['?']; f = face('bold', 100); size = 33
    rows = [words] if sum(len(w) for w in words) < 15 else [words[:-2], words[-2:]] if len(words) > 3 else [words[:-1], words[-1:]]
    for r, row in enumerate(rows):
        widths = [f.getlength(w)*size/100 + 28 for w in row]; x = -(sum(widths) + 10*(len(row) - 1))/2
        y = 40 + (r - (len(rows) - 1)/2)*70
        for w, width in zip(row, widths):
            hidden = w is words[-1] and u < .5
            o.box(x, y - 30, x + width, y + 30, ORANGE if w is words[-1] else PAPER, 10)
            o.text(x + width/2, y, '?' if hidden else w, size); x += width + 10
    n = min(3, len(it))
    for k in range(n): thing(o, it[k], (k - (n - 1)/2)*120, -88 + 5*math.sin(u*8 + k), .92, u)


def gate(o, u, it, la):
    # Checked at the gate: the first gets through, the second is stopped.
    s = side()
    for k in (-1, 1): o.box(k*62 - 13, -120, k*62 + 13, 96, shade(0), 6)
    o.box(-92, -146, 92, -104, ORANGE, 10); word = pick(la, 0) or 'CHECK'
    if heard(word) or not pick(la, 0) and STAGE.get('heard') is None: o.text(0, -125, word, min(24, 250/max(1, len(word))))
    first = u < .5; v = u*2 if first else u*2 - 1
    lift = ramp(v, .3, .5) if first else 0
    o.line([(-52, 40 - 110*lift), (52, 40 - 110*lift)], RED, 12)
    name = it[0] if first else pick(it, 1, it[0])
    x = -178 + 356*v if first else -178 + 104*ramp(v, 0, .45)
    thing(o, name, s*x, 38, .92, u)
    if first and v > .5: thing(o, 'tick', s*150, -76, .62, u)
    if not first and v > .4: thing(o, 'cross', -s*128, -76, .62, u)
    o.box(-204, 92, 204, 108, WOOD, 6)
    tag(o, 0, 132, pick(la, 1 if first else 2), size=23, most=230)


def spotlight(o, u, it, la):
    # Of everything in the row, attention lands on the one that matters: the last item named.
    n = min(4, len(it)); names = it[:n]; labels = [pick(la, k) for k in range(n)]
    gap = 400/n; now = min(n - 1, int(u*n*1.35))
    x = (now - (n - 1)/2)*gap
    o.poly([(x - 16, -146), (x + 16, -146), (x + 62, 62), (x - 62, 62)], '#fff3b0', 0)
    o.box(-204, 60, 204, 76, WOOD, 6); o.box(x - 26, -156, x + 26, -134, GREY, 8, 0)
    for k in range(n):
        big = 1.12 if k == now else .8
        thing(o, names[k], (k - (n - 1)/2)*gap, 60 - 50*big, big*min(1, gap/112), u)
        tag(o, (k - (n - 1)/2)*gap, 104, labels[k], GOLD if k == now else PAPER, 22, gap - 12)


def call(o, u, it, la):
    # A phone ringing with somebody's name on it, before anyone has answered.
    shake = 3*math.sin(u*95) if (u*7) % 1 < .55 else 0
    o = o.at(shake, 26, .86)
    o.box(-104, -172, 104, 172, INK, 26); o.box(-92, -158, 92, 158, '#2f4a6d', 18, 0)
    o.oval(0, -82, 42, 42, SKY, w=0); thing(o, it[0], 0, -80, .7, u)
    if heard(pick(la, 0)): boxed(o, 0, 6, 80, 18, la[0]); o.text(0, 6, la[0], 34, PAPER)
    o.text(0, 40, 'Calling' + '.'*(1 + int(u*11) % 3), 21, '#c9d8ea')
    for x, c, turn in ((-48, RED, 2.2), (48, LEAF, 0)):
        o.oval(x, 104, 27, 27, c); o.line(arc(x, 106 if turn else 104, 12, 9, 180 if turn else 0, 360 if turn else 180), PAPER, 7)
    for r in (1, 2):
        if (u*7) % 1 < .55:
            for s in (-1, 1): o.line(arc(s*(112 + 13*r), -78, 13, 26 + 9*r, 90 if s < 0 else -90, 270 if s < 0 else 90), GOLD, 6)


def screen(o, u, it, la):
    # A computer screen where somebody else is at work: the name on top, the thing it takes, and a bar that fills by itself.
    o = o.at(0, 30, .95)
    o.box(-204, -160, 204, 128, INK, 22); o.box(-190, -108, 190, 114, '#2f4a6d', 12, 0)
    for k, c in enumerate((RED, GOLD, LEAF)): o.oval(-176 + 25*k, -134, 8, 8, c, w=0)
    if heard(pick(la, 0)): boxed(o, 32, -134, 120, 17, la[0]); o.text(32, -134, la[0], 29, PAPER)
    thing(o, it[0], -112, 2 - 7*abs(math.sin(u*16)), .98, u)
    if pick(la, 1): boxed(o, 72, -70, 112, 15, la[1]); o.text(72, -70, la[1] + '.'*(1 + int(u*23) % 3), 25, '#dbe6f2')
    o.box(-34, -42, 178, -16, '#1c2f45', 12, 0)
    # The opening runs from .62 to 1 (draw, below); the bar reaches its end just before the cut.
    o.box(-30, -38, -30 + 204*(.3 + .7*ramp(u, .62, .95)), -20, LEAF, 9, 0)
    o.poly([(-34, 128), (34, 128), (44, 152), (-44, 152)], STEEL)


def waves(o, u, it, la):
    # Two voices as waveforms, one real and one copied, so alike that nobody could tell.
    for r, (y, c) in enumerate(((-74, LEAF), (74, RED))):
        o.box(-200, y - 62, 200, y + 62, felt() if r == 0 else '#4a2430', 18)
        for k in range(17):
            h = 9 + 40*abs(math.sin(k*1.7 + .6)*math.sin(k*.53 + 1.1 + u*9))*(1 if r == 0 else .95)
            o.box(-90 + 16.5*k - 5, y - h, -90 + 16.5*k + 5, y + h, c, 4, 0)
        tag(o, -148, y, pick(la, r), c, 24, 98)


def locked(o, u, it, la):
    # Something is held back behind a locked door: the money stays until the check is made.
    o = o.at(0, -34, .94); p = ramp(u, .1, .45); back = 16*math.sin(math.pi*ramp(u, .45, .7))
    o.box(-206, 104, 206, 118, WOOD, 6)
    thing(o, 'vault', 92, 6, 2.15, u)
    thing(o, it[0], -158 + 38*p - back, 52, 1.5, u)
    if u > .45: thing(o, 'cross', -120, -46, .8*ramp(u, .45, .55), u)
    tag(o, -128, 138, pick(la, 0), size=23, most=150); tag(o, 92, 138, pick(la, 1), size=23, most=190)


def big_checklist(o, u, words):
    # The rule to save, across the whole width: numbered rows that are ticked as they are said.
    n = len(words); gap = 94; f = face('bold', 100)
    size = min([31.] + [330/max(1, f.getlength(w)/100) for w in words])
    for k, word in enumerate(words):
        y = (k - (n - 1)/2)*gap; on = heard(word)
        o.box(-222, y - 40, 222, y + 40, PAPER if on else shade(k), 16)
        o.oval(-184, y, 25, 25, LEAF if on else CREAM)
        if on: o.line([(-195, y), (-187, y + 9), (-172, y - 10)], PAPER, 7)
        else: o.text(-184, y, str(k + 1), 27)
        o.text(28, y, word, size)


def checklist(o, u, words):
    # The closing frame: what to do, each line ticked as it is said.
    n = len(words); gap = 86
    for k, word in enumerate(words):
        y = (k - (n - 1)/2)*gap; on = heard(word)
        o.box(-150, y - 34, 170, y + 34, PAPER if on else shade(k), 14)
        o.oval(-112, y, 24, 24, LEAF if on else CREAM)
        if on:
            o.line([(-122, y), (-114, y + 9), (-100, y - 10)], PAPER, 7)
            f = face('bold', 100); size = min(33, 212/max(1, f.getlength(word)/100))
            o.text(42, y, word, size)


FACE = [(x*16.6 + (8.3 if y % 2 else 0), y*14.8) for y in range(-5, 6) for x in range(-5, 5)]
FACE = [(x, y) for x, y in FACE if (x/75)**2 + (y/86)**2 < .86]


def big_face(o, x, y, name):
    # A face seen from the front, large enough to put dots on.
    thing(o, name, x, y + 50, 3.1, 0)


def dots(o, u, it, la):
    # A phone sends out dots, and they land one after another on a face.
    s = side(); fx = s*76
    thing(o, it[-1] if len(it) > 1 else 'phone', -s*158, 20, .95, 0)
    big_face(o, fx, -40, it[0])
    n = max(6, int(len(FACE)*ramp(u, .02, .7)))
    for k, (x, y) in enumerate(sorted(FACE, key=lambda q: s*q[0])[:n]):
        if k >= n - 5 and u < .75: o.line([(-s*132, -8), (fx + x, y - 40)], GOLD, 3)
        o.oval(fx + x, y - 40, 5, 5, GOLD, w=0)
    tag(o, fx, 100, pick(la, 0), GOLD, 25, 230)


def depth(o, u, it, la):
    # The same face as heights: near parts are big and warm, far parts small and cool.
    s = side(); fx = -s*40
    big_face(o, fx, -40, it[0])
    p = ramp(u, .02, .55)
    for x, y in FACE:
        near = max(0., 1 - math.hypot(x/80, y/91)); nose = math.exp(-((x/15)**2 + ((y - 10)/26)**2)); h = clamp(.6*near + .55*nose)
        r = 5.3 + 4.8*h*p
        o.oval(fx + x, y - 40, r, r, '#5b8def' if h < .22 else '#4fc3a1' if h < .42 else '#ffd166' if h < .72 else '#ff7a45', w=0)
    for k, (y, to) in enumerate(((-34, (fx + s*12, -30)), (30, (fx + s*45, 4)))):
        if k < len(la) and heard(la[k]) and la[k]:
            o.line([to, (s*112, y - 4)], PAPER, 5); tag(o, s*150, y, la[k], '#ff9d73' if k == 0 else '#8fd9c2', 25, 120)


def road(o, u, it, la):
    # Vehicles on one road, each with its phone sending its place. They bunch up, and the road turns red.
    s = side(); n = 5; p = ramp(u, .25, .8)
    o.box(-206, 20, 206, 104, '#4a5058', 14)
    for k in range(7): o.box(-190 + 58*k, 59, -160 + 58*k, 65, PAPER, 2, 0)
    colour = LEAF if p < .35 else GOLD if p < .7 else RED
    o.box(-206, 112, 206, 128, colour, 7)
    for k in range(n):
        x = -170 + 85*k; x += p*(72 - x)*.36 + 9*math.sin(u*9 + k)*(1 - p)
        thing(o, it[k % len(it)], s*x, 34, .72, 0)
        beat = (u*5 + k*.3) % 1
        o.oval(s*x, -30, 7 + 9*beat, 7 + 9*beat, None, SKY, 4); o.oval(s*x, -30, 6, 6, SKY, w=0)
    tag(o, -s*100, -86, pick(la, 0), SKY, 25, 190); tag(o, s*90, -86, pick(la, 1), GOLD, 25, 190)


def forecast(o, u, it, la):
    # A line up to now, then a dotted guess that goes on from it.
    def level(x): return 34 - 46*math.sin((x + 200)/62) - 16*math.sin((x + 200)/27)
    o.box(-206, -132, 206, 132, felt(), 18)
    now = 24; p = ramp(u, .05, .8)
    pts = [(x, level(x)) for x in range(-186, now + 1, 6)]
    o.line(pts, SKY, 9)
    o.line([(now, -112), (now, 112)], PAPER, 3); o.oval(now, level(now), 11, 11, PAPER, w=0)
    end = now + (186 - now)*max(.12, p)
    for x in range(now + 18, 187, 20):
        if x <= end: o.oval(x, level(x), 6.5, 6.5, GOLD, w=0)
    thing(o, it[0], min(end, 170), level(min(end, 170)) - 30, .52, 0)
    tag(o, -96, 104, pick(la, 0), SKY, 24, 170); tag(o, 112, 104, pick(la, 1), GOLD, 24, 170)


def dial(o, u, it, la):
    # Every next word has its bar. Turning the dial up lets the shorter bars grow.
    s = side(); p = ramp(u, .5, .92); n = min(3, len(it))
    o.box(-206, 84, 206, 98, WOOD, 5)
    for k, (low, high) in enumerate(((150, 104), (46, 88), (22, 74))[:n]):
        x = s*(-150 + 82*k); h = (low + (high - low)*p)*(.3 + .7*ramp(u, .02 + .05*k, .22 + .05*k))
        o.box(x - 27, 84 - h, x + 27, 84, ORANGE if k == 0 else shade(k), 7)
        thing(o, it[k], x, 48 - h, .5, 0)
    cx, cy = s*138, 6; a = math.radians(-215 + 250*p)
    o.oval(cx, cy, 58, 58, PAPER); o.oval(cx, cy, 40, 40, '#cfd8dc', w=0)
    for k in range(6):
        t = math.radians(-215 + 50*k); o.oval(cx + 74*math.cos(t), cy + 74*math.sin(t), 5, 5, (SKY, SKY, MINT, GOLD, ORANGE, RED)[k], w=0)
    o.line([(cx, cy), (cx + 46*math.cos(a), cy + 46*math.sin(a))], RED, 9)
    tag(o, -s*70, 126, pick(la, 0), size=25, most=200); tag(o, cx, 104, pick(la, 1), GOLD, 24, 150)


LAYOUTS = {'road': road, 'forecast': forecast, 'dial': dial, 'dots': dots, 'depth': depth, 'space': close, 'sort': sort, 'steps': steps, 'versus': versus, 'funnel': funnel, 'numbers': numbers, 'bars': bars,
           'loop': loop, 'grid': grid, 'layers': layers, 'target': target, 'hill': hill, 'lens': lens_view, 'line': line,
           'scale': scale, 'bridge': bridge, 'heap': heap, 'blank': blank, 'gate': gate, 'spotlight': spotlight, 'call': call, 'screen': screen, 'waves': waves, 'locked': locked}
# How each layout is described to the script's writer: what it shows, and what its items and labels mean.
GUIDE = {
    'road': 'vehicles on a road that bunch into a jam (1 to 3 vehicles; 2 labels), only for a line about traffic',
    'forecast': 'a line up to now that goes on as a dotted guess (1 item riding on it; 2 labels: known, predicted)',
    'dial': 'bars for the possible next words and a dial that evens them out (3 items; 2 labels: the bars, the dial), only for the temperature setting',
    'dots': 'a phone puts dots all over a face (1 item: person; 1 label), only for a line about scanning a face',
    'depth': 'a face as a depth map, near parts warm and far parts cool (1 item: person; 2 labels: nose, cheek), only for a line about face depth',
    'space': 'a map of meaning: things alike sit close, the last item far away (3 or 4 items, a label for each)',
    'sort': 'things drop into two boxes (4 to 6 items: first half goes left, second half right; 2 labels, the names of the boxes)',
    'steps': 'one thing leads to the next (3 items, 3 labels)',
    'versus': 'two things compared side by side (2 items, 2 labels)',
    'funnel': 'many things go in, one comes out (3 or 4 items, the last is what comes out; 1 label)',
    'numbers': 'a thing turned into a row of numbers (1 or 2 items, a label for each)',
    'bars': 'how likely or how much, the first item highest (3 or 4 items, a label for each)',
    'loop': 'a cycle that repeats (3 items, 3 labels)',
    'grid': 'many of the same with a few odd ones found (2 items: the usual one, the odd one; 1 label)',
    'layers': 'something simple rises through three layers and comes out finished (2 items: in, out; 3 labels, one per layer from the bottom)',
    'target': 'every try lands closer (1 item; 2 labels: first try, later try)',
    'hill': 'rolling down to the lowest point, step by step (1 item; 2 labels: start, end)',
    'lens': 'one thing looked at closely (1 item; 3 labels, what stands out)',
    'line': 'from less to more, or then to now (3 items in order, 3 labels)',
    'scale': 'a balance that tips to the first item (2 items, 2 labels)',
    'bridge': 'something known carried over to a new place (2 items, 2 labels)',
    'heap': 'a handful against a heap (2 items: few, many; 2 labels)',
    'blank': 'a short phrase with its last word hidden, then worked out (1 to 3 items; the labels are the words, at most 5)',
    'gate': 'a check that lets one through and stops the other (2 items; 3 labels: the check, let through, stopped)',
    'spotlight': 'attention moves along a row and stops at the last item, the one that matters (3 or 4 items, a label for each)',
    'call': 'a phone ringing with a name on it (1 item: who seems to call; 1 label: the name on the screen)',
    'screen': 'a computer screen where something is being done without the viewer (1 item: what is taken, sent or deleted, such as box, envelope, paper or lock; 2 labels: who does it, and the action, such as "installing app")',
    'waves': 'two voices as waveforms, a real one and its copy (1 item: mic; 2 labels)',
    'locked': 'something held back at a locked safe (1 item, such as cash; 2 labels: the thing, the check)'}
# Layouts that can stand in for each other when one would repeat.
KINDS = (('steps', 'bridge', 'loop', 'layers', 'line'), ('versus', 'scale', 'heap', 'gate'), ('space', 'sort', 'grid', 'spotlight', 'bars'),
         ('lens', 'numbers', 'blank', 'spotlight'), ('target', 'hill', 'line', 'bars'), ('funnel', 'steps', 'layers', 'sort'))
FEWEST = {'space': 3, 'sort': 4, 'steps': 2, 'versus': 2, 'funnel': 2, 'bars': 3, 'loop': 2, 'grid': 2, 'layers': 1, 'line': 3, 'scale': 2,
          'bridge': 2, 'heap': 1, 'gate': 2, 'spotlight': 3}
# Layouts whose labels mean something of their own, so only a script that wrote them for that layout may use them.
OWN_LABELS = {'road', 'forecast', 'dial', 'dots', 'depth', 'call', 'screen', 'waves', 'locked', 'sort', 'layers', 'gate', 'blank', 'target', 'hill', 'lens', 'funnel', 'grid', 'heap'}
# Pictures made for one story each: a script written by hand may use them, the daily writer isn't told of them.
OWN_STORY = {'dots': {'person'}, 'depth': {'person'}, 'road': {'car', 'bus', 'auto', 'bike'}, 'dial': None}
MOST_LABEL = 16   # Letters on a label, or a few more where a picture has only one.
WIDE = {'screen': 18, 'grid': 24, 'funnel': 20, 'gate': 18}
REST = 14          # Reels an old fixed drawing rests before it may return: a week.
OPENING_REST = 6   # Reels before an opening layout may open another one: three days.
MEMORY = 120       # Reels in which the very same picture never returns: two months.


def clean(spec):
    """A picture a script asked for, made safe to draw, or None. Unknown things are left out."""
    if not isinstance(spec, dict): return None
    show = str(spec.get('show', '')).strip().lower()
    if show not in LAYOUTS: return None
    items = spec.get('items'); labels = spec.get('labels') or []
    if isinstance(items, str): items = [items]
    if isinstance(labels, str): labels = [labels]
    if not isinstance(items, list) or not isinstance(labels, list): return None
    pairs = [(known(x), k) for k, x in enumerate(items[:6])]
    kept = [(x, k) for x, k in pairs if x]
    if not kept or len(kept) < FEWEST.get(show, 1): return None
    labels = [re.sub(r'[^\w\s.,?!+\-\'’%₹]', '', ' '.join(str(x).split()))[:WIDE.get(show, MOST_LABEL)].strip() for x in labels[:6]]
    if show not in OWN_LABELS and len(kept) < len(pairs): labels = [pick(labels, k) for _, k in kept]
    if OWN_STORY.get(show) and not {x for x, _ in kept} <= OWN_STORY[show]: return None  # No dots on a bird.
    return {'show': show, 'items': [x for x, _ in kept], 'labels': labels}


def name_of(spec):
    """How a board picture is remembered in state.json, such as "space:chai+coffee+bat"."""
    return spec['show'] + ':' + '+'.join(spec['items'])


PLAIN = {'lens', 'versus', 'bridge', 'steps', 'line', 'spotlight'}


def swap(spec, avoid, last_used, anyway=()):
    """The same things in another layout of the same kind, the one that has rested longest. None if there is none."""
    options = []
    for kind in KINDS:
        if spec['show'] in kind: options += [x for x in kind if x != spec['show'] and x not in avoid and x not in options]
    options += [x for x in anyway if x != spec['show'] and x not in avoid and x not in options]
    ones = len(spec['items'])
    # Layouts that only set things side by side or in a row come first: a cycle, a balance or a funnel would say more than the words do.
    plain = ('lens',) if ones == 1 else ('versus', 'bridge') if ones == 2 else ('steps', 'line', 'spotlight')
    if spec['show'] in PLAIN: options += [x for x in plain if x != spec['show'] and x not in avoid and x not in options]
    same = spec['show'] not in OWN_LABELS
    options = [x for x in options if ones >= FEWEST.get(x, 1) and x not in ('road', 'forecast', 'dial', 'dots', 'depth', 'call', 'screen', 'waves', 'locked', 'blank', 'layers', 'gate', 'sort', 'grid')]
    if not options: return None
    show = min(options, key=lambda x: (x not in PLAIN, last_used.get(x, -1)))
    return {'show': show, 'items': spec['items'], 'labels': spec['labels'] if same and show not in OWN_LABELS else []}


def freshen(pictures, history, opening=True, opens=()):
    """Pictures for one Reel, in the order they appear: old drawings' names and clean board pictures. `history` holds
    recent Reels' picture names, oldest first. Returns the pictures with every repeat replaced, and a list of notes."""
    recent = [[v for v in reel if isinstance(v, str)] for reel in history]
    last_used, seen = {}, set()
    for n, reel in enumerate(recent):
        for v in reel: last_used[v.split(':')[0]] = n
    for reel in recent[-MEMORY:]: seen.update(v for v in reel if ':' in v)
    resting = {v for reel in recent[-REST:] for v in reel if ':' not in v}
    opened = {reel[0].split(':')[0] for reel in recent[-(OPENING_TURN if opens else OPENING_REST):] if reel}
    if opens: opened |= {x for x in LAYOUTS if x not in opens}  # Only these can show something going wrong.
    out, used, notes = [], set(), []
    for n, p in enumerate(pictures):
        board = isinstance(p, dict); show = p['show'] if board else p
        why = ('already in this Reel' if show in used else
               'the same picture was on screen before' if board and name_of(p) in seen else
               'shown in the last week' if not board and show in resting else
               'cannot open a Reel' if n == 0 and opens and show not in opens else
               'opened a recent Reel' if n == 0 and opening and show in opened else '')
        if why:
            new = None
            if board:
                avoid = used | (opened if n == 0 and opening else set())
                new = swap(p, avoid, last_used, opens if n == 0 else ())
                while new and name_of(new) in seen:
                    avoid = avoid | {new['show']}  # Each layout is tried once, so this always ends.
                    new = swap(p, avoid, last_used, opens if n == 0 else ())
            notes.append(f"{name_of(p) if board else p}: {why}" + (f", now {name_of(new)}" if new else ', left out'))
            p = new
        if p: used.add(p['show'] if isinstance(p, dict) else p)
        out.append(p)
    return out, notes


def fallback(scene, used, history, old):
    """A picture for a scene whose own ones could not be used: the first thing its text names, looked at closely, else the
    old drawing that has rested longest."""
    text = ' '.join(str(scene.get(k, '')) for k in ('narration', 'heading', 'body')).lower()
    seen = {v for reel in history[-MEMORY:] for v in reel}
    for thing_ in named(text):
        spec = {'show': 'lens', 'items': [thing_], 'labels': []}
        if 'lens' not in used and name_of(spec) not in seen: return spec
    last = {v: n for n, reel in enumerate(history) for v in reel}
    return min((x for x in old if x not in used), key=lambda x: last.get(x, -1))


# Pictures that can open a Reel with something going wrong: where the last item stands, the one that fails, and how big it is.
OPENS = {'call': lambda n: (0, -43, 48), 'screen': lambda n: (-106, 32, 62), 'steps': lambda n: (142 if n > 2 else 100, -46 if side() > 0 else -10, 62), 'versus': lambda n: (106, -18, 92), 'bridge': lambda n: (150, -2, 62),
         'lens': lambda n: (-side()*86, 0, 108), 'line': lambda n: (150, -28 - 8.4*(n - 1), 58 + 5*n), 'space': lambda n: (side()*120, 60, 58)}
OPENING_TURN = 3   # With so few of them, an opening layout rests three Reels.


def wrong(o, spec, u, text):
    # What goes wrong, on screen from the very first frame: a red ring round the thing that fails and a red plate that names it.
    x, y, r = OPENS[spec['show']](min(3, len(spec['items'])))
    r *= 1 + .05*abs(math.sin(u*14))
    o.oval(x, y, r, r, None, RED, 10)
    f = face('bold', 100); size = min(31, 190/max(1, f.getlength(text)/100)); w = f.getlength(text)*size/200 + 15
    x = max(-206 + w, min(206 - w, x)); top = y - r - (16 if spec['show'] in ('steps', 'bridge', 'line') else 30 if spec['show'] == 'call' else 2)
    if spec['show'] == 'screen': x, top = 68, 82  # Under the bar, so that the name on top stays free.
    boxed(o, x, top, w, size*.86, text)
    o.box(x - w, top - size*.86, x + w, top + size*.86, RED, 10); o.text(x, top, text, size, PAPER)


def draw(o, spec, u):
    bad = STAGE.get('wrong') if STAGE.get('scene') == 0 and spec['show'] in OPENS else None
    # The opening picture is complete in its first frame; after that only its small movements go on.
    if bad: u = .62 + .38*u
    LAYOUTS[spec['show']](o, u, spec['items'], spec['labels'])
    if bad: wrong(o, spec, u, bad)
