"""Everyday things in clay, for the teacher's board (board.py): about seventy small models a script can ask for by name.

Each one is drawn around (0, 0) inside a box of about 100 by 100, standing on y = 50, with the same shapes as the
other illustrations, so it becomes a clay model in 3D, a clay piece in 2D or a flat drawing without extra work."""

import math
import re

from motion import INK, LILAC, MINT, ORANGE, PAPER, RED, SKY, curve, star

GOLD, STEEL, WOOD, GREY, CREAM = '#ffd46b', '#d2d8c9', '#c98a4b', '#3a4f52', '#fff8e5'
LEAF, TEA, BROWN, PINK, BLUE = '#6fbf73', '#b8692e', '#7a4a2b', '#f4a7c4', '#4d8fd6'
SKIN = '#c98a5e'


def arc(cx, cy, rx, ry, a, b, n=18):
    return [(cx + rx*math.cos(math.radians(a + (b - a)*k/n)), cy + ry*math.sin(math.radians(a + (b - a)*k/n))) for k in range(n + 1)]


# Food and drink

def chai(o, t):
    o.poly([(-26, -22), (26, -22), (19, 50), (-19, 50)], CREAM)
    o.poly([(-23, -8), (23, -8), (18, 46), (-18, 46)], TEA, 0)
    for k in (-9, 9): o.line([(k + 4*math.sin(t*6 + j + k), -30 - 9*j) for j in range(3)], PAPER, 4)


def coffee(o, t):
    o.line(arc(30, 14, 17, 17, -80, 80), PAPER, 9)
    o.box(-36, -16, 30, 48, PAPER, 12)
    o.oval(-3, -14, 33, 10, BROWN, w=3)
    for k in (-14, 8): o.line([(k + 4*math.sin(t*6 + j + k), -28 - 9*j) for j in range(3)], PAPER, 4)


def lemon(o, t):
    o.poly(curve((-46, 8), (-24, -40), (24, -40), (46, 8)) + curve((46, 8), (24, 52), (-24, 52), (-46, 8)), GOLD)
    o.poly(curve((-4, -30), (10, -56), (34, -52), (38, -44)) + [(-4, -30)], LEAF, 3)


def honey(o, t):
    o.box(-34, -24, 34, 50, '#e79a2f', 14)
    o.box(-28, -40, 28, -22, PAPER, 6)
    o.box(-24, -2, 24, 28, CREAM, 6, 2)
    o.oval(0, 13, 9, 8, ORANGE, w=2)


def apple(o, t):
    o.oval(-15, 12, 27, 35, RED); o.oval(15, 12, 27, 35, RED)
    o.line([(0, -18), (5, -42)], BROWN, 6)
    o.poly(curve((5, -32), (14, -54), (34, -50), (36, -40)) + [(5, -32)], LEAF, 3)


def mango(o, t):
    o.poly(curve((-40, 20), (-46, -30), (10, -52), (32, -22)) + curve((32, -22), (56, 16), (12, 62), (-40, 20)), '#f6a634')
    o.oval(16, 4, 15, 20, '#f07f4b', w=0)
    o.poly(curve((8, -36), (20, -58), (40, -54), (44, -44)) + [(8, -36)], LEAF, 3)


def banana(o, t):
    o.poly(curve((-44, -22), (-34, 44), (30, 52), (48, 2)) + curve((48, 2), (20, 26), (-14, 18), (-30, -26)), GOLD)
    o.box(-46, -34, -30, -20, BROWN, 3, 2)


def pizza(o, t):
    o.poly([(-44, -30), (44, -30), (0, 50)], '#ffcf70')
    o.box(-50, -42, 50, -24, WOOD, 9)
    for x, y in ((-18, -8), (16, -10), (0, 18)): o.oval(x, y, 9, 9, RED, w=2)


def icecream(o, t):
    o.poly([(-24, 0), (24, 0), (0, 50)], WOOD)
    o.oval(0, -12, 30, 26, PINK); o.oval(4, -36, 7, 7, RED, w=2)


def samosa(o, t):
    o.poly([(0, -42), (48, 42), (-48, 42)], '#d9963f')
    o.line([(-2, -30), (-14, 32)], '#b97625', 4); o.line([(6, -22), (18, 32)], '#b97625', 4)


def chilli(o, t):
    o.poly(curve((-30, -26), (-6, 30), (24, 42), (46, 44)) + curve((46, 44), (20, 20), (8, 4), (-10, -34)), RED)
    o.line(curve((-20, -30), (-26, -42), (-22, -50), (-10, -52)), LEAF, 8)


def salt(o, t):
    o.poly([(-24, -18), (24, -18), (31, 50), (-31, 50)], PAPER)
    o.box(-25, -40, 25, -16, STEEL, 8)
    o.text(0, 18, 'S', 34)


def bread(o, t):
    o.box(-46, -12, 46, 46, WOOD, 18); o.oval(-20, -12, 26, 18, WOOD); o.oval(20, -12, 26, 18, WOOD)
    for x in (-22, 0, 22): o.line([(x - 6, -6), (x + 6, 10)], CREAM, 5)


# School and work

def book(o, t):
    o.box(-38, -46, 38, 48, ORANGE, 7); o.box(-28, -46, -20, 48, '#d96a2c', 0, 0)
    o.box(-10, -26, 28, -6, CREAM, 4, 2)


def books(o, t):
    for k, (c, w) in enumerate(((LILAC, 46), (ORANGE, 40), (MINT, 44))): o.box(-w, 26 - 27*k, w, 50 - 27*k, c, 5)


def pencil(o, t):
    o.poly([(-40, 28), (24, -36), (40, -20), (-24, 44)], GOLD)
    o.poly([(-40, 28), (-24, 44), (-48, 50)], CREAM, 3)
    o.poly([(24, -36), (34, -46), (50, -30), (40, -20)], PINK, 3)


def paper(o, t):
    o.box(-34, -48, 34, 48, PAPER, 5)
    for y, w in ((-26, 22), (-8, 16), (10, 22), (28, 8)): o.line([(-22, y), (w, y)], '#b5a78b', 5)


def laptop(o, t):
    o.box(-42, -36, 42, 24, INK, 7, 0); o.box(-35, -29, 35, 17, SKY, 3, 0)
    o.poly([(-42, 26), (42, 26), (54, 46), (-54, 46)], STEEL)


def robot(o, t):
    # A helper that acts by itself: an agent, a bot, an assistant.
    o.line([(0, -44), (0, -30)], STEEL, 6); o.oval(0, -48, 7, 7, ORANGE)
    o.box(-40, -32, 40, 30, SKY, 14); o.box(-30, -20, 30, 12, INK, 9, 0)
    for x in (-14, 14): o.oval(x, -4, 6, 7, MINT, w=0)
    o.box(-24, 34, 24, 50, STEEL, 6)


def terminal(o, t):
    # The window where commands run: a prompt and a line being typed.
    o.box(-48, -38, 48, 40, INK, 8); o.box(-48, -38, 48, -22, STEEL, 6, 0)
    for k, c in enumerate((RED, GOLD, LEAF)): o.oval(-38 + 13*k, -30, 4, 4, c, w=0)
    o.line([(-36, -8), (-24, 2), (-36, 12)], MINT, 6); o.line([(-14, 14), (14, 14)], PAPER, 6)


def webpage(o, t):
    o.box(-46, -44, 46, 46, PAPER, 8); o.box(-46, -44, 46, -26, ORANGE, 6, 0)
    o.box(-36, -16, -4, 12, SKY, 4, 0)
    for y in (-12, 2): o.line([(6, y), (36, y)], GREY, 5)
    for y in (22, 34): o.line([(-36, y), (30, y)], GREY, 5)


def calculator(o, t):
    o.box(-32, -48, 32, 50, GREY, 9, 0); o.box(-24, -40, 24, -18, MINT, 4, 0)
    for r in range(3):
        for c in range(3): o.box(-24 + 18*c, -8 + 18*r, -12 + 18*c, 4 + 18*r, ORANGE if c == 2 else PAPER, 3, 0)


def gradcap(o, t):
    o.box(-24, 0, 24, 30, GREY, 6)
    o.poly([(0, -34), (54, -8), (0, 18), (-54, -8)], INK if not o.clay else '#2c3f57')
    o.line([(34, -6), (38, 34)], GOLD, 5); o.oval(38, 38, 6, 8, GOLD, w=2)


def ruler(o, t):
    o.poly([(-52, 26), (40, -44), (52, -26), (-40, 44)], GOLD)
    for k in range(7): o.line([(-42 + 13*k, 24 - 10*k), (-37 + 13*k, 31 - 10*k)], INK, 3)


def bulb(o, t):
    o.box(-13, 22, 13, 46, STEEL, 5); o.oval(0, -10, 34, 36, GOLD)
    o.line([(-12, -6), (-5, -18), (0, -6), (5, -18), (12, -6)], BROWN, 4)


def trophy(o, t):
    for s in (-1, 1): o.line(curve((s*26, -36), (s*52, -34), (s*46, 0), (s*18, 4)), GOLD, 7)
    o.poly(curve((-32, -42), (-32, 18), (32, 18), (32, -42)), GOLD)
    o.box(-6, 4, 6, 30, GOLD, 2, 2); o.box(-24, 30, 24, 48, WOOD, 4)


def medal(o, t):
    o.poly([(-24, -48), (-4, -48), (10, -6), (-8, -2)], RED, 3); o.poly([(24, -48), (4, -48), (-10, -6), (8, -2)], BLUE, 3)
    o.oval(0, 20, 28, 28, GOLD); star(o, 0, 20, 17, ORANGE)


def dice(o, t):
    o.box(-38, -34, 38, 42, PAPER, 13)
    for x, y in ((-18, -14), (18, -14), (0, 4), (-18, 22), (18, 22)): o.oval(x, y, 7, 7, RED, w=0)


def puzzle(o, t):
    o.box(-38, -26, 30, 42, LILAC, 7); o.oval(-4, -32, 13, 13, LILAC); o.oval(36, 8, 13, 13, LILAC)


def scissors(o, t):
    o.line([(-22, -46), (16, 22)], STEEL, 9); o.line([(22, -46), (-16, 22)], STEEL, 9)
    for s in (-1, 1): o.oval(s*22, 34, 13, 13, None, ORANGE, 8)


def hammer(o, t):
    o.line([(-26, 46), (14, -14)], WOOD, 12); o.poly([(-12, -34), (12, -52), (46, -8), (26, 6)], STEEL)


# Getting around

def car(o, t):
    o.poly([(-30, 4), (-16, -24), (18, -24), (34, 4)], SKY); o.box(-50, 2, 50, 34, RED, 11)
    for x in (-27, 27): o.oval(x, 36, 13, 13, GREY, w=0); o.oval(x, 36, 6, 6, PAPER, w=0)


def bus(o, t):
    o.box(-52, -34, 52, 36, GOLD, 10)
    for x in (-34, -8, 18): o.box(x - 10, -24, x + 10, -2, GREY, 4, 0)
    o.box(34, -24, 46, 20, SKY, 3, 0)
    for x in (-28, 28): o.oval(x, 38, 12, 12, GREY, w=0); o.oval(x, 38, 5, 5, PAPER, w=0)


def auto(o, t):
    o.poly(curve((-46, 30), (-48, -34), (-10, -46), (22, -34)) + [(44, 6), (48, 30)], LEAF)
    o.poly(curve((-46, -8), (-44, -40), (-8, -46), (22, -34)) + [(16, -26), (-38, -8)], GOLD, 3)
    o.box(-14, -20, 14, 12, GREY, 5, 0)
    for x in (-28, 32): o.oval(x, 36, 12, 12, GREY, w=0); o.oval(x, 36, 5, 5, PAPER, w=0)


def bike(o, t):
    for x in (-28, 28): o.oval(x, 24, 21, 21, None, GREY, 7)
    o.line([(-28, 24), (-10, -10), (16, -10), (28, 24)], ORANGE, 7); o.line([(-10, -10), (2, 24), (16, -10)], ORANGE, 7)
    o.line([(16, -10), (12, -28), (26, -30)], GREY, 6); o.box(-22, -20, -2, -13, GREY, 3, 0)


def plane(o, t):
    o.poly([(-8, -4), (14, -44), (26, -44), (18, -4)], SKY, 3); o.poly([(-8, 6), (10, 40), (22, 40), (18, 6)], SKY, 3)
    o.poly([(-48, -20), (-36, -20), (-24, 2), (-44, 2)], ORANGE, 3); o.box(-46, -10, 50, 12, PAPER, 11)
    for x in (-12, 4, 20): o.oval(x, 0, 4, 4, BLUE, w=0)


def rocket(o, t):
    o.poly([(-10, 30), (10, 30), (0, 52)], ORANGE, 3)
    for s in (-1, 1): o.poly([(s*14, 6), (s*34, 34), (s*12, 30)], RED, 3)
    o.poly(curve((-20, 32), (-26, -20), (-10, -44), (0, -52)) + curve((0, -52), (10, -44), (26, -20), (20, 32)), PAPER)
    o.oval(0, -12, 9, 9, SKY, w=3)


# People and animals

def person(o, t):
    o.poly(curve((-40, 50), (-40, 10), (40, 10), (40, 50)), BLUE); o.oval(0, -16, 25, 28, SKIN)
    o.poly(curve((-26, -18), (-30, -56), (30, -56), (26, -18)) + curve((26, -18), (12, -34), (-10, -34), (-26, -18)), INK if not o.clay else '#33241c', 0)
    for x in (-9, 9): o.oval(x, -14, 3, 4, INK, w=0)
    o.line(curve((-8, -3), (-4, 3), (4, 3), (8, -3)), INK, 3)


def teacher(o, t):
    o.poly(curve((-42, 50), (-42, 8), (42, 8), (42, 50)), '#8b5e83'); o.oval(0, -14, 25, 28, SKIN)
    o.poly(curve((-26, -20), (-32, -56), (32, -56), (26, -20)) + curve((26, -20), (12, -36), (-10, -36), (-26, -20)), '#e8e6df', 0)
    for x in (-10, 10): o.oval(x, -13, 8, 8, None, GREY, 3)
    o.line(curve((-8, 2), (-4, 8), (4, 8), (8, 2)), INK, 3)


def cat(o, t):
    for s in (-1, 1): o.poly([(s*34, -44), (s*8, -26), (s*34, -6)], ORANGE)
    o.oval(0, 6, 38, 34, ORANGE)
    for x in (-14, 14): o.oval(x, 0, 5, 7, INK, w=0)
    o.poly([(-5, 14), (5, 14), (0, 20)], PINK, 0)
    for s in (-1, 1):
        for y in (12, 20): o.line([(s*14, y), (s*44, y - 4 + (y - 12))], PAPER, 3)


def dog(o, t):
    o.oval(0, 4, 34, 36, '#d9a066')
    for s in (-1, 1): o.poly(curve((s*22, -28), (s*52, -34), (s*52, 20), (s*32, 16)), BROWN, 3)
    o.oval(0, 20, 17, 13, CREAM, w=0); o.oval(0, 13, 7, 5, INK, w=0)
    for x in (-12, 12): o.oval(x, -6, 5, 6, INK, w=0)
    o.box(-5, 26, 5, 40, PINK, 5, 2)


def fish(o, t):
    o.poly([(20, 0), (50, -28), (50, 28)], ORANGE); o.oval(-8, 0, 40, 27, ORANGE)
    o.oval(-26, -6, 5, 6, INK, w=0); o.line(curve((-8, -18), (2, -8), (2, 8), (-8, 18)), CREAM, 4)


def bird(o, t):
    o.poly([(24, 6), (52, -8), (50, 16)], BLUE, 3); o.oval(0, 8, 32, 27, SKY); o.oval(-22, -18, 19, 18, SKY)
    o.poly([(-38, -20), (-56, -13), (-38, -8)], GOLD, 3); o.oval(-25, -21, 4, 5, INK, w=0)
    o.poly(curve((-4, 0), (18, -14), (34, 6), (10, 22)), BLUE, 3)


def elephant(o, t):
    o.oval(12, 2, 38, 34, '#9fb0bd'); o.oval(-20, -12, 24, 24, '#9fb0bd'); o.oval(-6, -10, 14, 20, '#b9c7d1')
    o.line(curve((-38, -8), (-56, 10), (-48, 36), (-36, 40)), '#9fb0bd', 12)
    for x in (-8, 30): o.box(x - 9, 24, x + 9, 50, '#9fb0bd', 5)
    o.oval(-28, -16, 3, 4, INK, w=0)


# Technology

def phone(o, t):
    o.box(-27, -50, 27, 50, INK, 10, 0); o.box(-21, -41, 21, 41, SKY, 5, 0); o.box(-13, -26, 13, -10, PAPER, 5, 0); o.box(-13, 0, 13, 16, MINT, 5, 0)


def chip(o, t):
    for p in (-22, 0, 22):
        for a, b in (((p, -48), (p, 48)), ((-48, p), (48, p))): o.line([a, b], GOLD, 6)
    o.box(-34, -34, 34, 34, '#2c4060', 8, 0); o.text(0, 0, 'AI', 30, PAPER, 'mono')


def camera(o, t):
    o.box(-20, -40, 12, -20, GREY, 5, 0); o.box(-48, -28, 48, 40, GREY, 11, 0); o.oval(0, 6, 26, 26, STEEL); o.oval(0, 6, 16, 16, BLUE, w=0)
    o.oval(-6, 0, 5, 5, PAPER, w=0); o.oval(34, -14, 6, 6, RED, w=0)


def headphones(o, t):
    o.line(arc(0, 6, 38, 44, 180, 360), GREY, 10)
    for s in (-1, 1): o.box(s*38 - 12, 0, s*38 + 12, 44, ORANGE, 9)


def battery(o, t):
    o.box(-9, -48, 9, -36, STEEL, 3); o.box(-27, -38, 27, 48, PAPER, 9)
    for k in range(3): o.box(-18, 24 - 23*k, 18, 40 - 23*k, LEAF, 3, 0)


def gear(o, t):
    for k in range(8):
        a = t*2 + k*math.pi/4
        o.line([(26*math.cos(a), 26*math.sin(a)), (44*math.cos(a), 44*math.sin(a))], LILAC, 17)
    o.oval(0, 0, 33, 33, LILAC); o.oval(0, 0, 13, 13, GREY, w=0)


def cloud(o, t):
    for x, y, r in ((-26, 8, 22), (24, 8, 24), (-4, -10, 28)): o.oval(x, y, r, r, PAPER)
    o.box(-40, 6, 42, 32, PAPER, 13, 0)


def database(o, t):
    for k in range(3): o.box(-34, 16 - 30*k, 34, 44 - 30*k, (SKY, MINT, LILAC)[k], 12); o.oval(22, 30 - 30*k, 4, 4, GREY, w=0)


def lock(o, t):
    o.line(arc(0, -14, 21, 26, 180, 360), STEEL, 10); o.box(-32, -14, 32, 44, GOLD, 9)
    o.oval(0, 8, 7, 7, GREY, w=0); o.line([(0, 12), (0, 28)], GREY, 6)


def key(o, t):
    o.oval(-26, -4, 20, 20, None, GOLD, 11); o.line([(-8, -4), (48, -4)], GOLD, 10)
    for x in (30, 44): o.line([(x, -2), (x, 18)], GOLD, 8)


def wifi(o, t):
    for r, c in ((46, SKY), (30, MINT)): o.line(arc(0, 34, r, r, 220, 320), c, 10)
    o.line(arc(0, 34, 62, 62, 225, 315), LILAC, 10); o.oval(0, 34, 8, 8, ORANGE)


def mic(o, t):
    o.line(arc(0, -4, 28, 32, 0, 180), STEEL, 6); o.line([(0, 28), (0, 46)], STEEL, 7); o.box(-20, 43, 20, 50, STEEL, 3)
    o.box(-16, -50, 16, 14, ORANGE, 16)
    for y in (-34, -22, -10): o.line([(-9, y), (9, y)], CREAM, 3)


def speaker(o, t):
    o.box(-32, -50, 32, 50, GREY, 9, 0); o.oval(0, 16, 22, 22, LILAC); o.oval(0, 16, 8, 8, GREY, w=0); o.oval(0, -26, 11, 11, MINT)


def tv(o, t):
    o.box(-52, -40, 52, 28, INK, 7, 0); o.box(-45, -33, 45, 21, SKY, 3, 0); o.poly([(-10, -20), (-10, 8), (16, -6)], PAPER, 0); o.box(-22, 38, 22, 46, GREY, 3, 0); o.box(-5, 28, 5, 40, GREY, 0, 0)


# Things

def ball(o, t):
    o.oval(0, 4, 36, 36, RED); o.line(curve((-14, -29), (4, -12), (4, 20), (-14, 37)), CREAM, 4); o.line(curve((14, -29), (-2, -12), (-2, 20), (14, 37)), CREAM, 4)


def bat(o, t):
    o.line([(20, -48), (10, -26)], GREY, 10); o.poly([(0, -28), (20, -20), (2, 46), (-24, 36)], WOOD)


def football(o, t):
    o.oval(0, 4, 38, 38, PAPER); o.poly([(16*math.cos(-math.pi/2 + k*math.tau/5), 4 + 16*math.sin(-math.pi/2 + k*math.tau/5)) for k in range(5)], INK, 0)
    for k in range(5):
        a = -math.pi/2 + k*math.tau/5
        o.line([(17*math.cos(a), 4 + 17*math.sin(a)), (34*math.cos(a), 4 + 34*math.sin(a))], INK, 4)


def guitar(o, t):
    o.line([(8, -8), (36, -44)], BROWN, 10); o.box(30, -52, 46, -38, BROWN, 3, 2)
    o.oval(-16, 24, 27, 24, ORANGE); o.oval(4, -2, 18, 17, ORANGE); o.oval(-9, 14, 9, 9, BROWN, w=0)


def drum(o, t):
    o.box(-38, -14, 38, 40, RED, 9); o.oval(0, -14, 38, 13, CREAM)
    for x in (-26, 0, 26): o.line([(x, 2), (x + 12, 34)], GOLD, 4)
    o.line([(-40, -48), (-8, -18)], WOOD, 6); o.line([(40, -48), (10, -18)], WOOD, 6)


def note(o, t):
    o.line([(-16, 28), (-16, -36), (28, -46), (28, 16)], LILAC, 9); o.oval(-26, 30, 14, 11, LILAC); o.oval(18, 18, 14, 11, LILAC)


def clock(o, t):
    o.oval(0, 0, 44, 44, ORANGE); o.oval(0, 0, 34, 34, PAPER, w=0)
    a = t*3 - math.pi/2
    o.line([(0, 0), (24*math.cos(a), 24*math.sin(a))], INK, 5); o.line([(0, 0), (12, 10)], INK, 6)


def calendar(o, t):
    o.box(-40, -38, 40, 46, PAPER, 8); o.box(-40, -38, 40, -14, RED, 8)
    for r in range(3):
        for c in range(4): o.box(-30 + 17*c, -6 + 17*r, -20 + 17*c, 4 + 17*r, ORANGE if (r, c) == (1, 2) else '#c6b99c', 2, 0)


def pin(o, t):
    o.poly([(-24, -4), (0, 50), (24, -4)], RED); o.oval(0, -16, 30, 30, RED, w=0); o.oval(0, -16, 12, 12, PAPER, w=0)


def flag(o, t):
    o.line([(-26, -48), (-26, 50)], STEEL, 7)
    o.poly(curve((-22, -46), (0, -56), (18, -32), (46, -42)) + curve((46, 0), (18, 10), (0, -14), (-22, -4)), LEAF)


def star_points(x, y, r):
    return [(x + (r if k % 2 == 0 else r*.45)*math.sin(k*math.pi/5), y - (r if k % 2 == 0 else r*.45)*math.cos(k*math.pi/5)) for k in range(10)]


def cash(o, t):
    # A stack of notes with no currency on them.
    for k in range(3): o.box(-46, 14 - 15*k, 46, 30 - 15*k, shade_of_green(k), 4)
    o.box(-46, -34, 46, -10, LEAF, 5); o.oval(0, -22, 9, 9, '#e8f4dc', w=0); o.box(-9, -34, 9, 30, PAPER, 2)


def shade_of_green(k):
    return ('#5f9a56', '#7cb26f', '#6ea562')[k % 3]


def vault(o, t):
    o.box(-46, -44, 46, 44, STEEL, 9); o.box(-36, -34, 36, 34, GREY, 7)
    o.oval(0, 0, 21, 21, STEEL); o.oval(0, 0, 8, 8, GOLD)
    for k in range(4):
        a = k*math.pi/2 + .6; o.line([(9*math.cos(a), 9*math.sin(a)), (27*math.cos(a), 27*math.sin(a))], GOLD, 6)


def coin(o, t):
    o.oval(0, 2, 40, 40, GOLD); o.oval(0, 2, 30, 30, None, '#d99f2b', 4); o.poly(star_points(0, 2, 17), '#d99f2b', 0)  # No country's sign: the channel is for everyone.


def wallet(o, t):
    o.box(-46, -26, 46, 40, BROWN, 11); o.box(-38, -38, 34, -18, LEAF, 4); o.box(-46, -20, 46, 40, '#94592f', 11); o.box(20, 0, 52, 22, GOLD, 6)


def bag(o, t):
    o.line(arc(0, -24, 18, 20, 180, 360), BLUE, 7); o.box(-36, -28, 36, 50, BLUE, 16); o.box(-24, 8, 24, 40, SKY, 8)


def shoe(o, t):
    o.poly([(-46, -22), (-14, -22), (8, 2), (44, 12), (48, 32), (-46, 32)], ORANGE); o.box(-50, 28, 52, 42, PAPER, 6)
    for k in range(3): o.line([(-12 + 10*k, -12 + 9*k), (-2 + 10*k, -20 + 9*k)], PAPER, 4)


def umbrella(o, t):
    o.line([(0, -40), (0, 36)] + arc(9, 36, 9, 11, 180, 20, 8), GREY, 6); o.poly(arc(0, 0, 50, 46, 180, 360) + [(33, 6), (17, 0), (0, 6), (-17, 0), (-33, 6)], RED)


def sun(o, t):
    for k in range(8):
        a = t + k*math.pi/4
        o.line([(34*math.cos(a), 34*math.sin(a)), (48*math.cos(a), 48*math.sin(a))], ORANGE, 8)
    o.oval(0, 0, 28, 28, GOLD)


def rain(o, t):
    cloud(o.at(0, -12, .9), t)
    for k in range(4): y = 22 + ((t*60 + k*11) % 26); o.line([(-27 + 18*k, y), (-31 + 18*k, y + 11)], SKY, 6)


def moon(o, t):
    o.poly(arc(0, 0, 42, 42, 60, 300) + curve((21, -36), (-16, -22), (-16, 22), (21, 36)), GOLD)


def tree(o, t):
    o.box(-8, 10, 8, 50, WOOD, 3); o.oval(0, -14, 38, 34, LEAF); o.oval(-20, 6, 20, 18, LEAF, w=0); o.oval(20, 6, 20, 18, LEAF, w=0)


def flower(o, t):
    o.line([(0, 0), (0, 50)], LEAF, 7); o.oval(14, 32, 13, 6, LEAF, w=2)
    for k in range(6): a = k*math.tau/6; o.oval(20*math.cos(a), -18 + 20*math.sin(a), 13, 13, PINK, w=2)
    o.oval(0, -18, 12, 12, GOLD)


def house(o, t):
    o.box(-34, -8, 34, 48, CREAM, 4); o.poly([(-48, -4), (0, -48), (48, -4)], RED); o.box(-10, 14, 10, 48, WOOD, 3); o.box(16, 4, 28, 18, SKY, 2, 2)


def shop(o, t):
    o.box(-42, -14, 42, 48, PAPER, 4); o.box(-30, 4, 2, 32, SKY, 3); o.box(12, 4, 32, 48, WOOD, 3)
    for k in range(5): o.box(-50 + 20*k, -40, -30 + 20*k, -10, RED if k % 2 == 0 else CREAM, 5, 2)


def hospital(o, t):
    o.box(-40, -34, 40, 48, PAPER, 5); o.box(-10, 20, 10, 48, SKY, 3)
    o.box(-7, -26, 7, 10, RED, 2, 0); o.box(-18, -15, 18, -1, RED, 2, 0)


def envelope(o, t):
    o.box(-48, -30, 48, 36, PAPER, 6); o.line([(-44, -26), (0, 8), (44, -26)], ORANGE, 6)


def chat(o, t):
    o.poly([(-26, 20), (-34, 46), (0, 22)], MINT, 3); o.box(-46, -38, 46, 26, MINT, 18)
    for x in (-20, 0, 20): o.oval(x, -6, 6, 6, GREY, w=0)


def heart(o, t):
    o.poly(curve((0, 44), (-70, -6), (-34, -56), (0, -20)) + curve((0, -20), (34, -56), (70, -6), (0, 44)), RED)


def tick(o, t):
    o.oval(0, 0, 42, 42, LEAF); o.line([(-20, 2), (-6, 17), (22, -15)], PAPER, 11)


def cross(o, t):
    o.oval(0, 0, 42, 42, RED); o.line([(-15, -15), (15, 15)], PAPER, 11); o.line([(15, -15), (-15, 15)], PAPER, 11)


def question(o, t):
    o.oval(0, 0, 44, 44, LILAC); o.text(0, 0, '?', 62)


def starry(o, t):
    pts = []
    for k in range(10):
        a, r = -math.pi/2 + k*math.pi/5, 46 if k % 2 == 0 else 20
        pts.append((r*math.cos(a), r*math.sin(a)))
    o.poly(pts, GOLD)


def magnet(o, t):
    o.line([(-26, 44), (-26, 2)] + arc(0, 2, 26, 32, 180, 360) + [(26, 44)], RED, 18)
    for s in (-1, 1): o.box(s*26 - 9, 32, s*26 + 9, 48, STEEL, 2)


def thermometer(o, t):
    o.box(-10, -50, 10, 28, PAPER, 10); o.oval(0, 32, 18, 18, RED); o.box(-4, -16, 4, 28, RED, 4, 0)


def box(o, t):
    o.box(-42, -18, 42, 46, WOOD, 4); o.poly([(-42, -18), (-54, -38), (-8, -38), (0, -18)], '#dba567', 3); o.poly([(42, -18), (54, -38), (8, -38), (0, -18)], '#dba567', 3)
    o.box(-9, -18, 9, 8, CREAM, 0, 0)


def gift(o, t):
    o.box(-40, -8, 40, 48, LILAC, 5); o.box(-46, -24, 46, -4, LILAC, 5); o.box(-7, -24, 7, 48, RED, 0, 0)
    for s in (-1, 1): o.oval(s*15, -34, 14, 9, None, RED, 7)


def fire(o, t):
    w = 4*math.sin(t*14)
    o.poly(curve((-28, 48), (-52, 4), (-6, -10), (-4 + w, -52)) + curve((-4 + w, -52), (12, -20), (54, 2), (28, 48)), ORANGE)
    o.poly(curve((-14, 48), (-24, 22), (0, 10), (2, -10)) + curve((2, -10), (8, 12), (26, 24), (14, 48)), GOLD, 0)


def drop(o, t):
    o.poly(curve((0, -50), (-12, -22), (-34, -4), (-34, 14)) + arc(0, 14, 34, 34, 180, 0) + curve((34, 14), (34, -4), (12, -22), (0, -50)), SKY)


def ladder(o, t):
    for s in (-1, 1): o.line([(s*22, -50), (s*22, 50)], WOOD, 8)
    for y in (-34, -12, 10, 32): o.line([(-22, y), (22, y)], WOOD, 7)


def medicine(o, t):
    o.box(-26, -24, 26, 50, ORANGE, 9); o.box(-30, -42, 30, -22, PAPER, 5); o.box(-20, -2, 20, 30, CREAM, 3, 2)
    o.box(-3, 4, 3, 24, RED, 0, 0); o.box(-10, 11, 10, 17, RED, 0, 0)


def brush(o, t):
    o.line([(40, -46), (-4, 6)], WOOD, 9); o.poly(curve((-10, -2), (-40, 6), (-28, 40), (-48, 46)) + curve((-48, 46), (-6, 52), (14, 30), (4, 10)), BLUE)


def glasses(o, t):
    for s in (-1, 1): o.oval(s*24, 4, 20, 19, None, GREY, 7); o.line([(s*44, 0), (s*52, -12)], GREY, 6)
    o.line(curve((-5, 0), (-2, -8), (2, -8), (5, 0)), GREY, 6)


def mirror(o, t):
    o.line([(0, 18), (0, 50)], WOOD, 11); o.oval(0, -14, 31, 35, WOOD); o.oval(0, -14, 23, 27, SKY, w=0); o.line([(-10, -20), (4, -34)], PAPER, 5)


THINGS = {f.__name__: f for f in (
    chai, coffee, lemon, honey, apple, mango, banana, pizza, icecream, samosa, chilli, salt, bread, book, books, pencil,
    paper, laptop, robot, terminal, webpage, calculator, gradcap, ruler, bulb, trophy, medal, dice, puzzle, scissors, hammer, car, bus, auto, bike,
    plane, rocket, person, teacher, cat, dog, fish, bird, elephant, phone, chip, camera, headphones, battery, gear, cloud,
    database, lock, key, wifi, mic, speaker, tv, ball, bat, football, guitar, drum, note, clock, calendar, pin, flag, coin, cash, vault,
    wallet, bag, shoe, umbrella, sun, rain, moon, tree, flower, house, shop, hospital, envelope, chat, heart, tick, cross,
    question, magnet, thermometer, box, gift, fire, drop, ladder, medicine, brush, glasses, mirror)}
THINGS['star'] = starry
# Other names a script may use for the same thing.
ALSO = {'tea': 'chai', 'cup': 'coffee', 'mug': 'coffee', 'jar': 'honey', 'fruit': 'apple', 'notebook': 'book', 'library': 'books',
        'pen': 'pencil', 'document': 'paper', 'note paper': 'paper', 'letter': 'envelope', 'mail': 'envelope', 'email': 'envelope',
        'computer': 'laptop', 'agent': 'robot', 'ai agent': 'robot', 'coding agent': 'robot', 'bot': 'robot', 'chatbot': 'robot', 'assistant': 'robot', 'shell': 'terminal', 'command line': 'terminal',
        'command': 'terminal', 'code': 'terminal', 'website': 'webpage', 'web page': 'webpage', 'browser': 'webpage', 'site': 'webpage', 'ai': 'chip', 'model': 'chip', 'brain': 'chip', 'student': 'person', 'face': 'person',
        'friend': 'person', 'user': 'person', 'professor': 'teacher', 'rickshaw': 'auto', 'taxi': 'car', 'cycle': 'bike',
        'bicycle': 'bike', 'aeroplane': 'plane', 'airplane': 'plane', 'puppy': 'dog', 'kitten': 'cat', 'smartphone': 'phone',
        'mobile': 'phone', 'photo': 'camera', 'headset': 'headphones', 'earphones': 'headphones', 'settings': 'gear',
        'server': 'database', 'data': 'database', 'cricket': 'bat', 'cricket ball': 'ball', 'cricket bat': 'bat', 'song': 'note',
        'music': 'note', 'watch': 'clock', 'time': 'clock', 'date': 'calendar', 'map': 'pin', 'location': 'pin', 'money': 'cash', 'notes': 'cash', 'bills': 'cash', 'bank': 'vault', 'safe': 'vault',
        'rupee': 'coin', 'purse': 'wallet', 'schoolbag': 'bag', 'backpack': 'bag', 'shoes': 'shoe', 'weather': 'sun', 'plant': 'flower',
        'home': 'house', 'store': 'shop', 'doctor': 'hospital', 'clinic': 'hospital', 'message': 'chat', 'speech': 'chat', 'like': 'heart',
        'love': 'heart', 'right': 'tick', 'yes': 'tick', 'correct': 'tick', 'wrong': 'cross', 'no': 'cross', 'unknown': 'question',
        'mystery': 'question', 'temperature': 'thermometer', 'parcel': 'box', 'package': 'box', 'present': 'gift', 'heat': 'fire',
        'hot': 'fire', 'cold': 'drop', 'water': 'drop', 'pill': 'medicine', 'paint': 'brush', 'spectacles': 'glasses', 'idea': 'bulb',
        'light': 'bulb', 'dictionary': 'book', 'ice cream': 'icecream', 'radio': 'speaker', 'movie': 'tv', 'video': 'tv', 'exam': 'paper',
        'word': 'chat', 'sentence': 'chat', 'text': 'chat', 'conversation': 'chat', 'reply': 'chat', 'answer': 'chat', 'file': 'paper', 'report': 'paper', 'rule': 'paper',
        'standard': 'paper', 'form': 'paper', 'record': 'database', 'app': 'box', 'install': 'box', 'installed': 'box', 'download': 'box', 'machine': 'laptop', 'coder': 'laptop',
        'hour': 'clock', 'minute': 'clock', 'second': 'clock', 'year': 'calendar', 'month': 'calendar', 'week': 'calendar', 'guess': 'question', 'surprise': 'question',
        'surprised': 'question', 'game': 'dice', 'chance': 'dice', 'luck': 'dice', 'helper': 'person', 'researcher': 'person', 'scientist': 'person', 'chef': 'person',
        'chili': 'chilli', 'spice': 'chilli', 'sugar': 'honey', 'jaggery': 'honey', 'tamarind': 'chilli', 'graduate': 'gradcap'}


# Everyday words that name a thing only as a label, never in the middle of a sentence: "like" is no heart there.
PROSE = set('like right no yes watch present light time safe hot cold date store love idea correct second notes bills star note box key flag pin'.split())


def named(text):
    """The things a spoken line names, in the order they are said."""
    out = []
    for w in re.findall(r"[a-z]+", str(text).lower()):
        x = None if w in PROSE or len(w) < 3 and w != 'ai' else known(w)
        if x and x not in out: out.append(x)
    return out


def known(name):
    name = ' '.join(str(name).lower().replace('_', ' ').replace('-', ' ').split())
    for x in (name, name.replace(' ', ''), name.rstrip('s')):
        if x in THINGS: return x
        if x in ALSO: return ALSO[x]
    return None


def thing(o, name, x, y, size=1., t=0.):
    # A thing standing at (x, y), its centre, at `size` times its usual 100 units.
    THINGS[name](o.at(x, y, size), t)
