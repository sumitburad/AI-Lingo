"""Render original illustrated motion graphics from the Reel script and its voice track."""

import bisect
import datetime as dt
import json
import math
import os
import random
import re
import subprocess
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

from align import scene_cuts, word_times
from sound import add_effects

W, H, FPS = 720, 1280, 30
ART_FPS = 15  # Clay poses a second: on twos, like stop motion.
POSES_3D = 12  # 3D clay poses a second, like stop motion on twos at 24 frames.
INK, PAPER, MINT, ORANGE = '#18282b', '#fff1cf', '#a2e4b9', '#ff8c4b'
LILAC, SKY, RED, GOLD = '#c6bbf8', '#a2d8ff', '#ff785f', '#ffd46b'
CORAL, PINK = '#ffb38a', '#f4a7c4'

# Scene backgrounds: (colour, pattern colour, heading colour, second heading line). Dark and light alternate.
TEAL, INDIGO, NAVY = ('#203b38', '#324f48'), ('#33335b', '#44446d'), ('#1d2f4a', '#2c4060')
PLUM, FOREST, WINE, SLATE = ('#3a2942', '#4b3856'), ('#22392b', '#31503d'), ('#47242f', '#5b3440'), ('#2b3138', '#3b434c')
SAND, PEACH, ROSE = ('#efcf91', '#e0b979'), ('#f5ab86', '#e79b78'), ('#f3b6b0', '#e6a19b')
BUTTER, SEAFOAM = ('#f6dd8c', '#e9cc72'), ('#b9e2d2', '#a3d3c1')
POWDER, LAVENDER = ('#b9d6f0', '#a2c5e4'), ('#d6cbf2', '#c3b6e8')
def dark(swatch, accent): return (*swatch, PAPER, accent)
def light(swatch, accent): return (*swatch, INK, accent)
# Each Reel takes one theme, so a week of Reels doesn't repeat the same five colours in the same order.
THEMES = [
    [dark(TEAL, MINT), light(SAND, '#9d3c1e'), dark(INDIGO, LILAC), light(PEACH, '#822d22'), dark(TEAL, MINT)],
    [dark(NAVY, GOLD), light(ROSE, '#822d22'), dark(FOREST, MINT), light(BUTTER, '#9d3c1e'), dark(NAVY, GOLD)],
    [dark(SLATE, SKY), light(SEAFOAM, '#1d5c63'), dark(PLUM, PINK), light(POWDER, '#1d4e89'), dark(SLATE, SKY)],
    [dark(WINE, GOLD), light(SEAFOAM, '#822d22'), dark(NAVY, SKY), light(ROSE, '#5b2a6e'), dark(WINE, GOLD)],
    [dark(FOREST, GOLD), light(LAVENDER, '#5b2a6e'), dark(TEAL, MINT), light(PEACH, '#822d22'), dark(FOREST, GOLD)],
    [dark(PLUM, CORAL), light(POWDER, '#1d4e89'), dark(SLATE, MINT), light(SAND, '#9d3c1e'), dark(PLUM, CORAL)],
]
PATTERNS = ('rings', 'dots', 'stripes', 'waves')
LAYOUTS = ('classic', 'centred', 'sticker', 'card')


def other_shade(colour):
    # The same family of colour, clearly lighter on a dark wall and clearly deeper on a light one.
    import colorsys
    h, l, s = colorsys.rgb_to_hls(*(int(colour[k:k + 2], 16)/255 for k in (1, 3, 5)))
    dim = l < .5
    r, g, b = colorsys.hls_to_rgb((h + (.09 if dim else -.05)) % 1, l + (.07 if dim else -.09), min(1, s*1.15))
    return '#' + ''.join(f'{round(255*v):02x}' for v in (r, g, b))


class Look:
    """One Reel's colours, background pattern, heading layout and ending. The logo, word tag and caption band stay."""

    def __init__(self, n):
        # n is the day times two, plus one for a lesson. Each kind steps through every theme, layout, pattern and
        # ending on consecutive days, and the news and the lesson on the same day never share one.
        self.n, self.scenes, self.turned = n, 5, False
        day, lesson = divmod(n, 2)
        self.theme = THEMES[(day + 3*lesson) % len(THEMES)]
        self.layout = LAYOUTS[(day + 2*lesson) % len(LAYOUTS)]
        self.pattern = PATTERNS[(day + day//len(PATTERNS) + lesson) % len(PATTERNS)]
        self.ending = (day + lesson) % 3

    def palette(self, i):
        # A sixth scene goes before the last one, on the middle scene's dark wall, so light and dark still take turns.
        if self.scenes == 6: i = (0, 1, 2, 3, 2, 4)[i % 6]
        colours = self.theme[i % len(self.theme)]
        # Halfway through a scene the wall may change its shade, to catch the eye again (reach.resets).
        return colours if not self.turned else (*(other_shade(c) for c in colours[:2]), *colours[2:])


def choose_look(script, day=None):
    # The morning news and the evening lesson differ, and so do consecutive days. REEL_LOOK picks one for tests.
    pick = os.getenv('REEL_LOOK', '')
    if pick.isdigit(): return Look(int(pick))
    day = day or dt.datetime.now(ZoneInfo('Asia/Kolkata')).date()
    return Look(day.toordinal()*2 + (script.get('kind') == 'lesson'))


# What is being drawn right now. The robot appears only in the first and last scenes; the pictures in between
# show people and things instead.
STAGE = {'mascot': True, 'look': Look(0)}
DEMO_TITLES = [('Open-book', 'AI.'), ('Find the', 'right page.'), ('Turn a source', 'into an answer.'),
               ('An old source?', 'Check the date.'), ('Think of', 'an open book.')]
INTEROP_TITLES = [('Two agents.', 'Two formats.'), ('What if they', 'could connect?'),
                  ('One cable.', 'Many devices.'), ('A shared', 'format.'), ('Just the', 'beginning.')]
VISUALS = ('book', 'search', 'chip', 'network', 'signal', 'collection', 'compare')
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')
# Bundled with their SIL Open Font Licences: Anton for headlines, Montserrat ExtraBold for the word-by-word captions.
OWN_FONTS = Path(__file__).with_name('assets') / 'fonts'
# Where the captions sit: below the picture and above Instagram's name, caption and audio lines, which cover roughly
# the bottom fifth of the screen, and clear of the like and share buttons on the right.
CAPTION_Y, CAPTION_WIDTH, CAPTION_X = 902, 560, 340
LAYER = 240  # Height of a caption layer: room for three stacked lines.
YELLOW, WHITE = '#ffe14d', '#ffffff'


def clamp(x):
    return min(1.0, max(0.0, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ramp(t, start, end):
    return smooth((t - start) / (end - start))


@lru_cache(maxsize=128)
def face(style, size):
    paths = {'bold': 'DejaVuSans-Bold.ttf', 'serif': 'DejaVuSerifCondensed-BoldItalic.ttf',
             'mono': 'DejaVuSansMono-Bold.ttf'}
    own = {'headline': 'Anton-Regular.ttf', 'caption': 'Montserrat-ExtraBold.ttf'}
    if style in own:
        path = OWN_FONTS / own[style]
        return ImageFont.truetype(str(path if path.exists() else FONT_DIR / 'DejaVuSans-Bold.ttf'), size)
    return ImageFont.truetype(str(FONT_DIR / paths[style]) if style in paths else style, size)


def wrap(text, font, width):
    lines = []
    for word in text.split():
        if lines and font.getlength(lines[-1] + ' ' + word) <= width:
            lines[-1] += ' ' + word
        else:
            lines.append(word)
    return lines


def is_clay(draw):
    return getattr(draw, 'clay', False)


class Ink:
    """Local illustration coordinates make an object movable as one piece. On a clay.Clay canvas every shape becomes a
    clay piece, and the ink outlines of the flat style are left out: clay pieces stand apart by light and shadow."""

    def __init__(self, draw, x, y, scale=1):
        self.d, self.x, self.y, self.s = draw, x, y, scale
        self.clay = is_clay(draw)

    def at(self, x, y, scale=1):
        # A smaller drawing that moves and scales with this one.
        return Ink(self.d, self.x + x*self.s, self.y + y*self.s, self.s*scale)

    def pts(self, points):
        if self.clay: return [(self.x + x*self.s, self.y + y*self.s) for x,y in points]
        return [(round(self.x + x*self.s), round(self.y + y*self.s)) for x,y in points]

    def width(self, w):
        return max(1., w*self.s) if self.clay else max(1, round(w*self.s))

    def line(self, points, color=INK, w=4):
        self.d.line(self.pts(points), fill=color, width=self.width(w), joint='curve')

    def poly(self, points, color, w=4, edge=INK):
        p = self.pts(points)
        self.d.polygon(p, fill=color)
        if w and not self.clay:
            self.d.line(p+[p[0]], fill=edge, width=max(1,round(w*self.s)), joint='curve')

    def box(self, left, top, right, bottom, color, radius=6, w=4):
        self.d.rounded_rectangle(self.pts([(left,top),(right,bottom)]), radius=max(0,round(radius*self.s)),
                                 fill=color, outline=INK if w and not self.clay else None, width=self.width(w))

    def oval(self, x, y, rx, ry, color=None, edge=INK, w=4):
        ring = color is None or not self.clay
        self.d.ellipse(self.pts([(x-rx,y-ry),(x+rx,y+ry)]), fill=color, outline=edge if w and ring else None,
                       width=self.width(w))

    def text(self, x, y, value, size, color=INK, style='bold', anchor='mm'):
        self.d.text(self.pts([(x,y)])[0], value, font=face(style,max(7,round(size*self.s))),
                    fill=color, anchor=anchor)


def star(o, x, y, radius, color, angle=0):
    pts=[]
    for i in range(16):
        a=angle+i*math.pi/8
        r=radius*(1 if i%2==0 else .34)
        pts.append((x+r*math.cos(a),y+r*math.sin(a)))
    o.poly(pts,color,0)


def curve(a,b,c,d,steps=22):
    return [tuple((1-t)**3*a[j]+3*(1-t)**2*t*b[j]+3*(1-t)*t*t*c[j]+t**3*d[j]
                  for j in (0,1)) for t in (i/steps for i in range(steps+1))]


def open_book(o, opening=1, turn=0, old=False, hours=True):
    # Both pages share a curved spine. The cover, page block and leaf travel in depth.
    w=52+140*opening
    def page(side):
        def pt(x,y): return (side*x*w, y)
        return (curve((0,-58),pt(.25,-93),pt(.63,-100),pt(1,-81)) +
                [pt(.96,78)] + curve(pt(.96,78),pt(.62,55),pt(.24,63),(0,96)))
    for drop,color in [(13,INK),(7,MINT if not old else RED),(0,PAPER)][o.clay:]:
        for side in (-1,1):
            o.poly([(x,y+drop) for x,y in page(side)],color,4)
    for side in (-1,1):
        for y in (-43,-26,-9,24,40):
            length=.74 if y<30 else .54
            o.line(curve((side*.14*w,y+7),(side*.3*w,y-7),(side*.58*w,y-8),(side*length*w,y-4)), '#b5a78b',2)
    if opening>.62:
        k=w*.50
        o.box(k-54,-37,k+54,11,RED if old else '#ffbc64',3,2)
        if hours:
            o.text(k,-13,'8 AM' if old else '9 AM',26)
        else:
            for yy in (-23,-11,-1): o.line([(k-36,yy),(k+24,yy)],INK,2)
        o.poly([(-w*.63,-81),(-w*.46,-88),(-w*.47,-28),(-w*.54,-37),(-w*.63,-24)],ORANGE,2)
    if 0 < turn < 1:
        x=w*math.cos(math.pi*turn)
        h=80*math.sin(math.pi*turn)
        leaf=curve((0,-58),(x*.30,-70-h*.5),(x*.65,-84-h),(x,-81-h*.65))
        leaf += [(x*.96,68-h*.65)]+curve((x*.96,68-h*.65),(x*.64,50-h),(x*.22,59),(0,96))
        o.poly(leaf,'#fff8e5',3)
        for y in (-35,-17,2):
            o.line(curve((x*.17,y+5),(x*.45,y-h*.35),(x*.63,y-h*.55),(x*.76,y-h*.65)), '#c6b99c',2)


def robot(o, t, glance=0, unsure=False):
    if not STAGE['mascot']: return
    if getattr(o.d, 'is3d', False): return o.d.robot(o.x, o.y, o.s, t, glance, unsure, STAGE.get('mouth'))
    if o.clay:
        from clay_art import clay_robot
        return clay_robot(o, t, glance, unsure)
    bob=3*math.sin(2*math.pi*t)
    o.line([(-32,55),(-39,75),(-53,75)],INK,8)
    o.line([(23,55),(30,73),(46,73)],INK,8)
    o.line([(10,-61),(21,-85+bob)],INK,5)
    o.oval(22,-86+bob,8,8,ORANGE,w=3)
    o.poly([(-61,-52),(-44,-64),(54,-64),(66,-51),(66,40),(52,54),(-49,54)],'#79a6a2')
    o.box(-64,-54,54,57,PAPER,16,5)
    o.box(-54,-39,43,28,INK,11,2)
    ex=glance*5
    blink = .5+.5*math.cos(2*math.pi*t)
    eye_h=3 if blink>.995 else 10
    for x in (-27,16):
        o.oval(x+ex,-8,5,eye_h,MINT,w=0)
    if unsure: o.line([(-37,-23),(-22,-20)],MINT,3)
    o.box(-40,38,-15,43,ORANGE,2,0)
    for x in (15,24,33): o.oval(x,40,2,2,INK,w=0)


def learner(o, t, asking=True):
    # A small clay learner beside the robot (extras.py): asks the opening question, then nods along at the end.
    if getattr(o.d, 'is3d', False):
        return o.d.learner(o.x, o.y, o.s, t, asking, STAGE.get('learner_mouth'))
    from lesson_art import person
    person(o.at(0, -26), t/4, seed=3, glance=1)


def headline_layer(text, key, accent):
    # The hook in huge letters over the first two seconds, with its key word on a coloured block, like the hooks
    # people stop scrolling for. White letters with a thick dark edge read on any set.
    words=text.upper().split()
    keys={k for k in (norm_word(x) for x in str(key or '').split()) if k}
    # The scene's key word when the headline has it, otherwise its longest word.
    if words and not keys&{norm_word(w) for w in words}: keys={norm_word(max(words,key=len))}
    room=640
    def length(row):
        # The highlighted word's block needs room on both sides.
        return f.getlength(' '.join(row))+sum(36 for w in row if norm_word(w) in keys)
    for size in range(138,60,-4):
        f=face('headline',size); space=f.getlength(' ')
        rows,row=[],[]
        for w in words:
            if row and length(row+[w])>room: rows.append(row); row=[]
            row.append(w)
        if row: rows.append(row)
        if len(rows)<=3 and all(length(r)<=room for r in rows): break
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    gap=size*.16; total=len(rows)*size+(len(rows)-1)*gap
    # Centre the letters themselves, which sit about a third of the size below the top of each line.
    top=470-total/2-size*.3
    for n,row in enumerate(rows):
        width=length(row); x=W/2-width/2; y=top+n*(size+gap)
        for w in row:
            wl=f.getlength(w)
            if norm_word(w) in keys:
                x+=18
                # The block hugs the letters themselves: Anton's capitals start well below the top of the line.
                x0,y0,x1,y1=d.textbbox((x,y),w,font=f)
                pad=max(8,size*.09)
                d.rounded_rectangle((x0-pad+4,y0-pad+4,x1+pad+4,y1+pad+4),radius=14,fill=INK)
                d.rounded_rectangle((x0-pad,y0-pad,x1+pad,y1+pad),radius=14,fill=accent)
                d.text((x,y),w,font=f,fill=INK)
                x+=18
            else:
                d.text((x,y),w,font=f,fill=PAPER,stroke_width=max(5,size//16),stroke_fill=INK)
            x+=wl+space
    return im


def norm_word(w):
    return re.sub(r'[^a-z0-9]','',str(w).lower())


def faded(layer, alpha):
    if alpha>=1: return layer
    out=layer.copy(); out.putalpha(layer.getchannel('A').point(lambda a:round(a*max(0.,alpha))))
    return out


def lens(o):
    o.line([(34,37),(78,85)],INK,23); o.line([(36,39),(75,80)],ORANGE,13)
    o.oval(0,0,60,60,None,INK,12);o.oval(0,0,53,53,None,'#fff7db',5)
    o.line(curve((-39,-12),(-35,-28),(-25,-36),(-11,-39)),PAPER,5)


def bubble(o, text, width=162, fill=PAPER):
    if not o.clay: o.box(-width/2+4,-31+6,width/2+4,31+6,INK,15,0)
    o.box(-width/2,-31,width/2,31,fill,15,4)
    o.poly([(-width*.25,29),(-width*.35,48),(-width*.06,29)],fill,3)
    o.line([(-width*.25+2,28),(-width*.06-1,28)],fill,5)
    o.text(0,-1,text,23)


def paper(o, old=False, answer=False):
    o.poly([(-54,-66),(33,-66),(56,-44),(56,66),(-54,66)],RED if old else PAPER)
    o.poly([(33,-66),(33,-44),(56,-44)],ORANGE,3)
    o.text(0,-27,'REPLY' if answer else ('OLD' if old else 'HOURS'),15,style='mono')
    o.box(-44,-3,45,32,'#ffbc64' if not old else '#ffc2a4',3,0)
    o.text(1,14,'8 AM' if old else '9 AM',21)
    o.line([(-33,47),(27,47)],INK,3)


def route(o, points, progress, color):
    o.line(points,INK,11);o.line(points,color,5)
    pos=clamp(progress)*(len(points)-1);i=min(int(pos),len(points)-2);u=pos-i
    x,y=(points[i][j]*(1-u)+points[i+1][j]*u for j in (0,1))
    o.oval(x,y,12,12,ORANGE,w=3)


def ground(draw,x,y,width):
    if is_clay(draw): return draw.shadow(x,y,width,15)
    Ink(draw,x,y).oval(0,0,width,15,'#142a2a',w=0)


def demo_art(image, i, u):
    draw=ImageDraw.Draw(image)
    allink=Ink(draw,0,0)
    bob=math.sin(math.tau*u)
    if i==0:
        # The question enters before the book unfolds; the little reader follows it.
        ground(draw,358,831,230)
        robot(Ink(draw,337+13*bob,538-12*ramp(u,0,.35),1.38),u,-1)
        bubble(Ink(draw,501,423-15*ramp(u,0,.25),.96),'Open when?',174)
        open_book(Ink(draw,340,720,1.48),ramp(u,.06,.52),ramp(u,.52,.87))
    elif i==1:
        ground(draw,350,795,244)
        open_book(Ink(draw,333,657,1.65),1,ramp(u,.03,.34))
        p=ramp(u,.24,.82)
        lx=166+327*p;ly=662-67*math.sin(math.pi*p)-24*p
        # The lens enlarges the actual moving print under it.
        diameter=112
        sample=image.crop((int(lx)-35,int(ly)-35,int(lx)+35,int(ly)+35))
        sample=sample.resize((diameter,diameter),Image.Resampling.BICUBIC)
        mask=Image.new('L',(diameter,diameter))
        ImageDraw.Draw(mask).ellipse((0,0,diameter-1,diameter-1),fill=255)
        image.paste(sample,(round(lx)-diameter//2,round(ly)-diameter//2),mask)
        lens(Ink(draw,lx,ly,1.1))
        if p>.96: star(allink,562,546,15,ORANGE,u)
    elif i==2:
        point=curve((141,594),(245,535),(212,732),(324,688))
        route(allink,point,ramp(u,0,.48),MINT)
        second=curve((367,680),(441,725),(439,512),(536,531))
        if u>.38: route(allink,second,ramp(u,.43,.87),LILAC)
        paper(Ink(draw,133,583-8*bob,.97))
        robot(Ink(draw,336,687-8*math.sin(math.pi*u),1.04),u,1)
        if u>.43:
            s=.4+.6*ramp(u,.43,.72)
            bubble(Ink(draw,524,524-8*ramp(u,.45,.8),s),'9 AM.',152,MINT)
        if .06<u<.78:
            outbound=u>=.49
            trail=second if outbound else point
            progress=ramp(u,.49,.78) if outbound else ramp(u,.06,.49)
            xx,yy=trail[round(progress*(len(trail)-1))]
            slip=Ink(draw,xx,yy-24,.84)
            slip.box(-39,-16,39,16,ORANGE,4,3)
            slip.text(0,0,'9 AM',16)
        if u>.76: star(allink,579,462,18*ramp(u,.76,.9),ORANGE,u)
    elif i==3:
        ground(draw,348,814,208)
        paper(Ink(draw,191+13*bob,663,1.34),old=True)
        robot(Ink(draw,443,707,1.28),u,-1,True)
        bubble(Ink(draw,450,516,1.14),'8 AM?',145)
        # A visible correction mark traces itself across the obsolete sheet.
        p=ramp(u,.38,.68)
        if p: allink.line([(128,731),(128+119*p,731-147*p)],'#b02d23',9)
        p=ramp(u,.57,.83)
        if p: allink.line([(132,598),(132+114*p,598+133*p)],'#b02d23',9)
    else:
        ground(draw,354,823,218)
        open_book(Ink(draw,336,694,1.42),1,ramp(u,.02,.32))
        robot(Ink(draw,375,511-10*bob,.87),u,-1)
        star(allink,539,572-10*bob,24,ORANGE,u*.5)
        if u>.28:
            p=ramp(u,.28,.79)
            allink.line(curve((487,656),(610,642),(591,566),(566,550))[:max(2,round(23*p))],MINT,4)


def choose_visual(scene):
    choice=scene.get('visual')
    if isinstance(choice,str) and choice in VISUALS:
        return choice
    text=' '.join(scene[k] for k in ('heading','body','narration')).lower()
    for motif,pattern in [('search',r'find|retriev|search'),('book',r'book|page|librar'),
                          ('network',r'connect|network|share'),('signal',r'audio|speak|sound|signal'),
                          ('compare',r'evaluat|compar|limit'),('collection',r'data|dataset|collect')]:
        if re.search(pattern,text): return motif
    return 'chip'


def topic_art(draw,scene,u,x=341,y=659,zoom=1):
    motif=choose_visual(scene)
    cx,cy=x,y
    o=Ink(draw,cx,cy,1.21*zoom)
    t=math.tau*u
    if motif in ('book','search'):
        open_book(o,.5+.5*ramp(u,0,.35),ramp(u,.35,.74),hours=False)
        if motif=='search': lens(Ink(draw,cx+zoom*(201*ramp(u,.1,.85)-108),cy-zoom*(9+42*math.sin(t/2)),.74*zoom))
    elif motif in ('network','collection'):
        nodes=[(-139,-66),(-93,102),(105,-100),(154,46),(-12,-130)]
        for j,(x,y) in enumerate(nodes):
            path=curve((x,y),(x*.6,y*1.3),(x*.2,y*.1),(0,0))
            route(o,path,(u+j/len(nodes))%1,MINT)
            o.oval(x,y,22,22,PAPER if j%2 else LILAC)
        if STAGE['mascot']: robot(Ink(draw,cx,cy,.82*zoom),u)
        else: hub(o,u)
    elif motif=='signal':
        for j in range(-11,12):
            x=j*12;h=9+(30+62*(1-abs(j)/12))*(.5+.5*math.sin(t*2+j*.59))
            o.box(x-4,-h,x+4,h,ORANGE if j%4==0 else MINT,3,2)
    elif motif=='compare':
        angle=.15*math.sin(t)
        def height(x): return x*math.sin(angle)
        o.poly([(-41,112),(0,-38),(41,112)],ORANGE)
        o.line([(-145,height(-145)-45),(145,height(145)-45)],INK,10)
        for x in (-117,117):
            y=height(x)-43
            o.line([(x-42,y+92),(x,y),(x+42,y+92)],PAPER,4)
            o.poly([(x-49,y+91),(x+49,y+91),(x+28,y+111),(x-28,y+111)],LILAC)
    else:
        for j in range(4):
            yy=-68+j*41
            route(o,curve((-168,yy),(-117,yy),(-117,yy*.7),(-79,yy*.7)),(u+j*.19)%1,MINT)
        if STAGE['mascot']: robot(Ink(draw,cx+31*zoom,cy+zoom*(9*math.sin(t)-9),1.52*zoom),u,math.sin(t))
        else: chip(o.at(26,0),u)


def hub(o, u):
    # Where the connections meet, when the robot isn't in the scene.
    pulse=1+.08*math.sin(math.tau*u*3)
    o.oval(0,0,58*pulse,58*pulse,None,MINT,3)
    o.oval(0,0,44,44,ORANGE,w=5)
    o.oval(0,0,18,18,PAPER,w=3)


def chip(o, u):
    # A processor with glowing paths, standing in for the robot in the middle scenes.
    for k in range(5):
        p=-64+k*32
        for a,b in (((p,-96),(p,-78)),((p,78),(p,96)),((-96,p),(-78,p)),((78,p),(96,p))):
            o.line([a,b],INK,9);o.line([a,b],GOLD,4)
    o.box(-80,-80,80,80,INK,16,0)
    o.box(-66,-66,66,66,'#2c4060',10,0)
    lit=int(u*8)%4
    for k,(x,y) in enumerate(((-38,-38),(38,-38),(38,38),(-38,38))):
        o.box(x-14,y-14,x+14,y+14,MINT if k==lit else '#4b6b8a',5,0)
    o.text(0,0,'AI',34,PAPER,'mono')



def plug(o, end, y, color):
    o.box(end-84,y-38,end-10,y+38,color,13,5)
    o.box(end-13,y-24,end+27,y+24,'#d2d8c9',6,4)
    o.box(end+11,y-14,end+20,y+14,INK,3,0)
    for dx in (62,50,38): o.line([(end-dx,y-17),(end-dx,y+17)],INK,3)


def socket(o,x,y):
    o.box(x-13,y-42,x+21,y+42,PAPER,7,5)
    o.box(x-6,y-28,x+10,y+28,INK,5,0)


def message_icon(o,x,y,shape,color):
    if shape=='triangle': o.poly([(x,y-13),(x+14,y+10),(x-14,y+10)],color,2)
    elif shape=='dot': o.oval(x,y,12,12,color,w=2)
    else: o.box(x-11,y-11,x+11,y+11,color,3,2)


def interop_art(draw,i,u):
    o=Ink(draw,0,0)
    phase=math.tau*u
    if i in (0,3):
        online=i==3
        for side,x in enumerate((168,496)):
            sub=Ink(draw,x,660+7*math.sin(phase+side),1.17)
            robot(sub,u+.18*side,1-2*side)
            msg=Ink(draw,x+7,495+3*math.cos(phase+side))
            msg.box(-47,-31,47,28,PAPER,13,4)
            msg.poly([(-21,24),(-29,41),(-4,25)],PAPER,3)
            message_icon(msg,3,-1,'square' if online or side==0 else 'triangle',
                         ORANGE if side==0 else SKY)
        if online:
            arc=curve((182,761),(237,831),(432,831),(486,761),60)
            o.line(arc,INK,15);o.line(arc,MINT,7)
            for off in (0,.48):
                idx=round(((1.6*u+off)%1)*(len(arc)-1));x,y=arc[idx]
                message_icon(o,x,y,'square',ORANGE)
        else:
            travel=math.sin(math.pi*u)**2
            message_icon(o,233+70*travel,648,'square',ORANGE)
            message_icon(o,431-65*travel,648,'triangle',SKY)
            o.line([(330,602),(315,651),(335,645),(319,689)],RED,5)
    elif i==1:
        order=[(136,603),(300,493),(513,587),(374,755)]
        for j in range(3):
            x,y=order[j];xx,yy=order[j+1]
            path=curve((x,y),(x+54,y-45),(xx-40,yy-32),(xx,yy),40)
            scale=ramp(u,j*.16,j*.16+.36)
            if scale: o.line(path[:max(2,round(len(path)*scale))],INK,8)
        for j,(x,y) in enumerate(order):
            robot(Ink(draw,x,y+6*math.sin(phase+j),.72),u+.12*j)
    elif i==2:
        dock=Ink(draw,494,622,1.04)
        dock.box(-77,-112,78,116,LILAC,24,5)
        dock.box(-62,-91,62,75,INK,10,3)
        dock.oval(0,95,8,8,PAPER,w=3)
        socket(o,416,660)
        p=ramp(u,.13,.65);end=230+168*p
        path=curve((-28,721),(85,824),(120+60*p,656),(end-65,660),60)
        o.line(path,INK,35);o.line(path,ORANGE,24)
        plug(o,end,660,ORANGE)
        if p>.97:
            bolt=[(495,557),(463,610),(488,610),(478,644),(520,587),(495,587)]
            o.poly(bolt,MINT,0)
            for j in (-1,0,1):
                o.line([(554,578+j*20),(565+11*math.sin(phase)**2,578+j*28)],PAPER,3)
    else:
        # The bridge is being built. The dotted final section stays open.
        stations=[(145,673),(344,573),(523,688)]
        arc=curve(stations[0],(198,685),(264,542),stations[1],40)
        o.line(arc,INK,13);o.line(arc,MINT,6)
        arc=curve(stations[1],(431,534),(466,694),stations[2],40)
        for j in range(0,38,5): o.line(arc[j:j+3],PAPER,4)
        for j,(x,y) in enumerate(stations):
            robot(Ink(draw,x,y+4*math.sin(phase+j),.77),u+.2*j)
        lens(Ink(draw,461+15*math.sin(phase),634,.63))


def reel_style():
    # 3D claymation by default; a run's reel_style or the repository variable REEL_STYLE can ask for 2D clay (clay) or
    # the flat look (flat) instead. If Blender can't run, a 3D Reel is drawn in 2D clay.
    style=os.getenv('REEL_STYLE','3d').strip().lower()
    return style if style in ('3d','clay','flat') else '3d'


def clay_style():
    return reel_style()!='flat'


def background(i,look=None,clay=False):
    look=look or STAGE['look']
    if clay:
        from clay_art import clay_set
        return clay_set(look,i)
    base,ink,_,_=look.palette(i)
    im=Image.new('RGB',(W,H),base);d=ImageDraw.Draw(im)
    # An off-centre printed pattern connects the changing compositions.
    cx,cy=[(333,673),(250,655),(373,680),(385,665),(336,654)][i%5]
    if look.pattern=='rings':
        for radius in (179,202,229,261,298,341):
            d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=ink,width=2)
    elif look.pattern=='dots':
        # A halftone that swells towards the picture.
        for row,y in enumerate(range(20,H,38)):
            for x in range(20+19*(row%2),W,38):
                r=1.5+6.5*max(0.,1-math.dist((x,y),(cx,cy))/560)
                d.ellipse((x-r,y-r,x+r,y+r),fill=ink)
    elif look.pattern=='stripes':
        for k in range(-W,W+H,104):
            d.polygon([(k,0),(k+30,0),(k+30+.58*H,H),(k+.58*H,H)],fill=ink)
    else:
        for y in range(46,H,56):
            d.line([(x,y+10*math.sin(x/47+y/83+i)) for x in range(-12,W+24,12)],fill=ink,width=3)
    rng=random.Random(24+i)
    for _ in range(4700):
        x,y=rng.randrange(W),rng.randrange(H)
        d.point((x,y),fill=ink)
    return im


def bright(color):
    r,g,b=(int(color[k:k+2],16) for k in (1,3,5))
    return .299*r+.587*g+.114*b>140


def title_layer(lines,i,brand,tag='',most=3,look=None,kicker='',clay=False,compact=False):
    look=look or STAGE['look']
    if clay and clay!='source':
        # The same heading, made of clay letters with their own soft shadow.
        from clay import clayify
        return clayify(title_layer(lines,i,brand,tag,most,look,kicker,'source',compact),4.2,contact=(3,6,4.,.55))
    source=clay=='source'  # Drawn to be made into clay: no printed outlines or hard shadows.
    base,_,fg,accent=look.palette(i)
    im=Image.new('RGBA',(W,404));d=ImageDraw.Draw(im)
    mark=Ink(d,69,95,.62)
    for j in range(3 if brand else 0):
        mark.poly([(-26+j*15,9),(-17+j*15,-12),(-4+j*15,-12),(-13+j*15,9)],accent,0)
    d.text((102,94),brand,font=face('mono',21),anchor='lm',fill=fg)
    if tag:
        # Lessons keep the word being taught in view, for anyone who joins halfway.
        size=20
        while size>11 and face('mono',size).getlength(tag)>340: size-=1
        f=face('mono',size);width=f.getlength(tag)
        d.rounded_rectangle((640-width,75,672,113),radius=19,outline=accent,width=3)
        d.text((656,94),tag,font=f,anchor='rm',fill=fg)
    layout=look.layout
    centred=layout in ('centred','card')
    if layout not in ('sticker','card') and bright(base) and STAGE.get('labels'):
        # On a light wall, plain letters wash out (Antitrust, Data Retention and Clustering in Dec): each line gets its
        # own dark label instead.
        layout,centred='sticker',False
    top=156
    if kicker:
        # A small label above the heading, such as WORD OF THE DAY over a lesson's hook.
        d.text((W/2 if centred else 48,top),kicker,font=face('mono',19),anchor='mt' if centred else 'lt',fill=accent)
        top+=36
    room=540 if layout in ('sticker','card') else 598
    if layout=='card' and kicker: top+=16
    # Line spacing and the room each layout needs below its last line, so headings never run off the 404 px layer.
    gap,below={'sticker':(18,16),'card':(6,30)}.get(layout,(4,0))
    # Tall condensed capitals read at a glance on a phone, like the hooks people stop scrolling for.
    lines=tuple(x.upper() for x in lines) if isinstance(lines,tuple) else lines.upper()
    if compact: top=120
    size=66 if compact else 98
    while size>34:
        f=face('headline',size)
        rows=lines if isinstance(lines,tuple) else wrap(lines,f,room)
        bottom=top+(len(rows)-1)*(size+gap)+size*1.2+below
        if max(f.getlength(line) for line in rows)<room+12 and len(rows)<=most and bottom<=398: break
        size-=2
    if layout=='sticker':
        # Each line on its own printed label.
        for n,line in enumerate(rows):
            y=top+n*(size+18);fill=fg if n==0 else accent;width=f.getlength(line)
            d.rounded_rectangle((34,y-6,62+width,y+size+10),radius=10,fill=fill)
            d.text((48,y),line,font=f,fill=INK if bright(fill) else PAPER,anchor='lt')
    elif layout=='card':
        # A paper card, slightly turned, with the second line marked as if by a highlighter.
        card=Image.new('RGBA',(W,404));c=ImageDraw.Draw(card)
        height=len(rows)*(size+6)+40
        if not source: c.rounded_rectangle((50,top-14,W-42,top-14+height),radius=18,fill=INK)
        c.rounded_rectangle((42,top-22,W-50,top-22+height),radius=18,fill=PAPER,outline=None if source else INK,width=4)
        for n,line in enumerate(rows):
            y=top-2+n*(size+6);width=f.getlength(line)
            if n: c.rectangle((W/2-width/2-6,y+size*.48,W/2+width/2+6,y+size*.92),fill=ORANGE if bright(base) else accent)
            c.text((W/2-4,y),line,font=f,fill=INK,anchor='mt')
        card=card.rotate(-1.6 if look.n%2 else 1.6,resample=Image.Resampling.BICUBIC,center=(W/2,top+height/2))
        im.alpha_composite(card)
    else:
        for n,line in enumerate(rows):
            d.text((W/2 if centred else 48,top+n*(size+4)),line,font=f,fill=fg if n==0 else accent,
                   anchor='mt' if centred else 'lt')
    return im


LATIN = re.compile(r'[A-Za-zÀ-ɏ]+')


class MixedFont:
    """Noto Sans Devanagari has no Latin letters, so English words in Hindi captions (AI, GitHub) use DejaVu Sans."""

    def __init__(self, devanagari, latin):
        self.dev, self.lat = devanagari, latin

    def runs(self, text):
        out, pos = [], 0
        for m in LATIN.finditer(text):
            if m.start() > pos: out.append((text[pos:m.start()], self.dev))
            out.append((m.group(), self.lat)); pos = m.end()
        if pos < len(text): out.append((text[pos:], self.dev))
        return out

    def getlength(self, text):
        return sum(f.getlength(t) for t, f in self.runs(text))

    def draw(self, d, centre, text, **style):
        # Same visual centre as anchor 'mm', with every run sharing one baseline.
        ascent, descent = self.dev.getmetrics()
        x, baseline = centre[0] - self.getlength(text) / 2, centre[1] + (ascent - descent) / 2
        for t, f in self.runs(text):
            d.text((x, baseline), t, font=f, anchor='ls', **style)
            x += f.getlength(t)


def captions(text,fontpath):
    # Short phrases keep phone captions legible at the bottom of the picture.
    f=face(fontpath,37)
    if fontpath!='bold':
        f=MixedFont(f,face(str(FONT_DIR/'DejaVuSans.ttf'),34))
    phrases=[];words=[]
    for word in text.split():
        trial=words+[word]
        if words and (len(wrap(' '.join(trial),f,565))>2 or len(trial)>10):
            phrases.append(' '.join(words));words=[]
        words.append(word)
        if len(words)>=4 and re.search(r'[।?!.,;:]$',word):
            phrases.append(' '.join(words));words=[]
    if words: phrases.append(' '.join(words))
    if not phrases: raise ValueError('Empty caption')
    total=sum(len(p.split()) for p in phrases);ends=[];layers=[];used=0
    for phrase in phrases:
        used+=len(phrase.split());ends.append(used/total)
        im=Image.new('RGBA',(W,152));d=ImageDraw.Draw(im)
        rows=wrap(phrase,f,565)
        for n,line in enumerate(rows):
            centre=(336,68+(n-(len(rows)-1)/2)*51)
            if isinstance(f,MixedFont):
                f.draw(d,centre,line,fill=PAPER,stroke_width=1,stroke_fill=INK)
            else:
                d.text(centre,line,font=f,fill=PAPER,anchor='mm',stroke_width=1,stroke_fill=INK)
        layers.append(im)
    return ends,layers


def ease_back(x):
    # Overshoots a little before settling: the pop of a word that lands.
    x = clamp(x) - 1
    return 1 + 2.7 * x**3 + 1.7 * x**2


def zoom(img, z, cx=W/2, cy=650):
    # A camera push into the picture around (cx, cy), never showing past the frame's edge.
    if z <= 1.001: return img
    w, h = W / z, H / z
    left, top = min(max(cx - w/2, 0), W - w), min(max(cy - h/2, 0), H - h)
    return img.transform((W, H), Image.Transform.EXTENT, (left, top, left + w, top + h), Image.Resampling.BILINEAR)


def caption_text(word):
    # Captions in capitals, without commas, full stops or quotation marks; question and exclamation marks stay.
    t = re.sub(r'["“”]', '', word.replace('‘', "'").replace('’', "'"))
    return re.sub(r"^'+|[.,;:]+$|'+$", '', t).upper()


def same_word(a, b):
    a, b = re.sub(r'[^a-z0-9]', '', a.lower()), re.sub(r'[^a-z0-9]', '', b.lower())
    return bool(a) and (a == b or a.rstrip('s') == b.rstrip('s') or (a.endswith("s") and a[:-1] == b))


def punch_words(script, words):
    """The key word or words of each scene, lit up in a box when spoken: the script's "punch", else the term."""
    from lesson_art import short_name
    term = short_name(script.get('term', '') or '')
    marked = []
    for i, scene in enumerate(script['scenes']):
        idx = [k for k, w in enumerate(words) if w['scene'] == i]
        for phrase in ([scene['punch']] if isinstance(scene.get('punch'), str) else []) + [term]:
            target = [x for x in str(phrase or '').split() if re.search(r'\w', x)]
            if not target or len(target) > 3: continue
            hit = next((idx[a:a + len(target)] for a in range(len(idx) - len(target) + 1)
                        if all(same_word(words[idx[a + b]]['text'], target[b]) for b in range(len(target)))), None)
            if hit:
                marked.append(hit); break
    return marked


def pairs(chunks, together):
    # Two or three words a caption: a word on its own joins its neighbour where that leaves at most three.
    out = []
    for ks in chunks:
        if out and (len(ks) == 1 or len(out[-1]) == 1) and len(out[-1]) + len(ks) <= 3 and not (
                any(k in together for k in out[-1]) and any(k in together for k in ks)):
            out[-1] = out[-1] + ks
        else:
            out.append(list(ks))
    return out


def key_word(texts):
    # The word that carries a caption: its longest word that isn't a small one. None in a caption of small words.
    from reach import SMALL, plain
    best = [t for t in texts if len(plain(t)) >= 5 and plain(t) not in SMALL or any(c.isdigit() for c in t)]
    return max(best, key=len) if best else None


class WordCaptions:
    """Big captions, one to three words at a time, the spoken word lit up and the scene's key word boxed."""

    def __init__(self, words, cuts, punch, one=False):
        self.one = one  # One lit word a caption, chosen for its meaning, instead of the word being said.
        self.words, self.punch = words, {k for group in punch for k in group}
        self.group_of = {k: tuple(group) for group in punch for k in group}
        self.cache, self.chunks = {}, []
        together = {k: n for n, group in enumerate(punch) for k in group}
        for i in range(len(cuts) - 1):
            # Break at punctuation, then into even groups of at most three words, never splitting a key phrase.
            clauses, scene = [[]], []
            for k, w in enumerate(words):
                if w['scene'] != i or not caption_text(w['text']): continue
                clauses[-1].append(k)
                if re.search(r'[.,;:!?…—]["”’]?$', w['text']): clauses.append([])
            for clause in filter(None, clauses):
                parts = math.ceil(len(clause) / 3)
                sizes = [len(clause) // parts + (j < len(clause) % parts) for j in range(parts)]
                cut, bounds = 0, []
                for size in sizes[:-1]:
                    cut += size
                    while 0 < cut < len(clause) and together.get(clause[cut - 1], -1) == together.get(clause[cut], -2):
                        cut += 1
                    bounds.append(cut)
                for a, b in zip([0] + bounds, bounds + [len(clause)]):
                    if b > a: scene.append(clause[a:b])
            if one: scene = pairs(scene, together)
            for n, ks in enumerate(scene):
                start = cuts[i] if n == 0 else words[ks[0]]['start']
                self.chunks.append({'words': ks, 'start': start, 'end': cuts[i + 1]})
        for a, b in zip(self.chunks, self.chunks[1:]):
            b['start'] = max(b['start'], a['start'] + .01)
        self.starts = [c['start'] for c in self.chunks]

    def layer(self, chunk, active):
        key = (id(chunk), active)
        if key in self.cache: return self.cache[key]
        ks = chunk['words']
        texts = [caption_text(self.words[k]['text']) for k in ks]
        size, rows = self.fit(texts, ks)
        f = face('caption', size); space = f.getlength(' ') + 6; pad = round(size * .22)
        stroke = max(4, size // 10)
        lit = self.group_of.get(active, ())  # A key phrase lights up as one, in its box.
        bright_ = active
        if self.one:
            lit = next((self.group_of[k] for k in ks if k in self.group_of), ())
            best = None if lit else key_word(texts)
            bright_ = next((k for k, t in zip(ks, texts) if t == best), None)
        im = Image.new('RGBA', (W, LAYER)); shadow = Image.new('RGBA', (W, LAYER))
        d, s = ImageDraw.Draw(im), ImageDraw.Draw(shadow)
        step = round(size * 1.18)
        for r, row in enumerate(rows):
            base = LAYER / 2 - step * (len(rows) - 1) / 2 + r * step + size * .35
            x, placed = CAPTION_X - self.measure(size, texts, ks, row) / 2, []
            for n, i in enumerate(row):
                group = self.group_of.get(ks[i])
                if group and (n == 0 or self.group_of.get(ks[row[n - 1]]) != group): x += pad
                width = f.getlength(texts[i]); placed.append((i, x, width)); x += width
                if group and (n == len(row) - 1 or self.group_of.get(ks[row[n + 1]]) != group): x += pad
                x += space
            boxed = [p for p in placed if ks[p[0]] in lit]
            if boxed:
                d.rounded_rectangle((boxed[0][1] - pad, base - size * .86, boxed[-1][1] + boxed[-1][2] + pad, base + size * .2),
                                    radius=round(size * .2), fill=ORANGE, outline=INK, width=4)
            for i, x, _ in placed:
                s.text((x, base + 6), texts[i], font=f, anchor='ls', fill=(0, 0, 0, 170), stroke_width=stroke,
                       stroke_fill=(0, 0, 0, 170))
                if ks[i] in lit:
                    d.text((x, base), texts[i], font=f, anchor='ls', fill=INK)
                else:
                    d.text((x, base), texts[i], font=f, anchor='ls', fill=YELLOW if ks[i] == bright_ else WHITE,
                           stroke_width=stroke, stroke_fill='#111111')
        out = shadow.filter(ImageFilter.GaussianBlur(5))
        out.alpha_composite(im)
        self.cache[key] = out
        return out

    def measure(self, size, texts, ks, row):
        f = face('caption', size)
        groups = {self.group_of[ks[i]] for i in row if ks[i] in self.group_of}
        return (sum(f.getlength(texts[i]) for i in row) + (f.getlength(' ') + 6) * (len(row) - 1)
                + 2 * round(size * .22) * len(groups))

    def fit(self, texts, ks):
        # The biggest size that fits on one line; else two lines, split outside a key phrase if that fits; else a word
        # a line; else smaller.
        every = list(range(len(texts)))
        for size in range(66, 46, -2):
            if self.measure(size, texts, ks, every) <= CAPTION_WIDTH: return size, [every]
        if len(every) > 1:
            outside = [j for j in every[1:] if self.group_of.get(ks[j - 1]) is None or
                       self.group_of.get(ks[j - 1]) != self.group_of.get(ks[j])]
            for splits in (outside, every[1:]):
                for size in range(62, 38, -2) if splits else ():
                    widest = lambda j: max(self.measure(size, texts, ks, every[:j]), self.measure(size, texts, ks, every[j:]))
                    j = min(splits, key=widest)
                    if widest(j) <= CAPTION_WIDTH: return size, [every[:j], every[j:]]
            if len(every) <= 3:
                for size in range(56, 30, -2):
                    if all(self.measure(size, texts, ks, [i]) <= CAPTION_WIDTH for i in every): return size, [[i] for i in every]
        size = 46
        while size > 20 and self.measure(size, texts, ks, every) > CAPTION_WIDTH: size -= 2
        return size, [every]

    def at(self, ts):
        if not self.chunks: return None
        n = max(0, bisect.bisect_right(self.starts, ts) - 1)
        chunk = self.chunks[n]
        ks = chunk['words']
        # Light the word being said, a moment early so it never looks late.
        active = next((k for k in reversed(ks) if self.words[k]['start'] <= ts + .04), ks[0])
        im = self.layer(chunk, ks[0] if self.one else active)
        age = ts - chunk['start']
        # Each new group of words pops in, except the very first, which is already there in the opening frame.
        if age < .1 and chunk['start'] > 0:
            scale = .8 + .2 * ease_back(age / .1)
            small = im.resize((max(1, round(W * scale)), max(1, round(LAYER * scale))), Image.Resampling.BILINEAR)
            return small, (round(CAPTION_X - CAPTION_X * scale), round(CAPTION_Y - LAYER / 2 * scale))
        return im, (0, CAPTION_Y - LAYER // 2)


def scene_times(audio, seconds, scenes):
    # Favor pauses near word-weighted cuts without relying on a second speech API.
    detect=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(audio),'-vn','-af',
                           'silencedetect=noise=-36dB:d=0.16','-f','null','-'],
                          capture_output=True,text=True,check=True)
    gaps=[float(e)-float(d)/2 for e,d in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)',detect.stderr)]
    weights=[len(s['narration'].split()) for s in scenes]; timeline=[0.]
    for i in range(1,len(weights)):
        target=seconds*sum(weights[:i])/sum(weights)
        nearby=[g for g in gaps if abs(g-target)<1.0 and timeline[-1]+.6<g<seconds-.6]
        timeline.append(min(nearby,key=lambda g:abs(g-target),default=target))
    return timeline+[seconds]


WHIP,DISSOLVE=.26,.2  # Seconds of the move into a new scene, and into a scene's second picture.
BADGE_Y=322  # Under the one-line header and above the board.
HEADLINE_END=2.3  # Seconds the big hook headline stays up.
FADE=.45  # Seconds of each soft fade between pictures.


class Reel:
    """Every frame of one Reel, kept apart from the encoder so single frames and the cover can be checked."""

    def __init__(self,script,audio,seconds,demo=False,hindi=False,look=None):
        scenes=self.scenes=script['scenes'];self.script=script;self.demo=demo;self.hindi=hindi;self.seconds=seconds;self.audio=audio
        # When each word is said, for the word-by-word captions; scenes then cut in the pause between two scenes' words.
        self.words,self.timing=word_times(audio,scenes,seconds)
        cuts=scene_cuts(self.words,scenes,seconds) if self.timing=='aligned' else None
        self.timeline=cuts or (scene_times(audio,seconds,scenes) if audio else [seconds*k/len(scenes) for k in range(len(scenes)+1)])
        print('Caption timing:',self.timing)
        self.punch=punch_words(script,self.words)
        self.beats=[self.words[group[0]]['start'] for group in self.punch]
        caption_face='bold'
        if hindi:
            if not features.check('raqm'): raise RuntimeError('Hindi captions require complex text shaping')
            family,caption_face=subprocess.check_output(['fc-match','-f','%{family}\n%{file}','Noto Sans Devanagari'],text=True).splitlines()
            if 'Noto Sans Devanagari' not in family: raise RuntimeError('Install Noto Sans Devanagari for Hindi captions')
        self.lesson=lesson=script.get('kind')=='lesson'
        import extras
        self.headline=None
        self.learner=lesson and extras.on('learner')
        self.hinglish=extras.hinglish()
        self.soft=lesson and extras.on('teach')
        # Dark labels for headings on light walls come with the lesson changes; news headings stay as they were.
        STAGE['labels']=lesson and bool(extras.chosen())
        # Scenes that change picture halfway (lesson_art.lesson_scene), and when.
        self.swaps=[]
        if lesson and extras.on('pictures') or not demo and extras.on('deep'):
            from lesson_art import second_picture
            self.swaps=[self.timeline[i]+.5*(self.timeline[i+1]-self.timeline[i])
                        for i in range(1,len(scenes)-1) if second_picture(script,i)]
        # Sumit's 29 Dec rules (reach.py): pictures and labels follow the words, and the framing keeps changing.
        self.reach=extras.on('reach') and not demo and not hindi and not self.hinglish and bool(self.words)
        v=scenes[0].get('visual')
        self.cover_u=.45 if isinstance(v,dict) and v.get('show')=='call' else .8  # A ringing phone gives way to a second picture later on.
        self.plan,self.shots,self.alt,self.turns,self.badges,self.sheet=[],[],set(),{},{},[]
        STAGE['heard'],STAGE['turns']=None,{}
        # What goes wrong in the first picture (Sumit's opening rule of 29 Dec), drawn by board.wrong.
        STAGE['wrong']=str((script.get('opening') or {}).get('failure') or '') if self.reach else ''
        if self.reach:
            import reach
            script['scenes'][-1].get('checklist') or script['scenes'][-1].pop('checklist',None)
            self.turns=STAGE['turns']=reach.turns(script,self.words,self.timeline)
            self.swaps=[self.timeline[i]+self.turns[i]*(self.timeline[i+1]-self.timeline[i]) for i in sorted(self.turns)]
            self.plan=reach.reveals(script,self.words,self.timeline,self.turns)
            self.shots=reach.shots(self.timeline,self.swaps,seconds)
            self.alt=reach.resets(self.timeline,self.swaps)
        self.interop=not lesson and script.get('term','').strip().lower()=='interoperability' and 'cable' in scenes[2]['narration'].lower()
        self.look=STAGE['look']=look or choose_look(script)
        self.look.scenes=len(scenes)
        if extras.on('deep') and lesson: self.look.ending=(self.look.n//2+1)%6
        self.brand=os.getenv('BRAND_NAME','AI LINGO')
        # 3D claymation unless REEL_STYLE says otherwise: clay models moved like stop motion. The 3D look keeps the
        # clay headings, cards and captions, and falls back to 2D clay if Blender can't render it.
        self.style=reel_style()
        self.clay=self.style!='flat'
        self.held=(None,None)
        self.poses3d=None
        if self.clay and demo:
            # The RAG explainer plays in a clay library, after the storyboard.
            from clay_art import library_look
            self.look=STAGE['look']=library_look()
        self.headings=DEMO_TITLES if demo else (INTEROP_TITLES if self.interop else [s['heading'] for s in scenes])
        # Imported here because lesson_art draws with this module's tools.
        from lesson_art import lesson_scene, note_layer, picture, short_name
        self.tags,self.kickers,self.notes=['']*len(scenes),['']*len(scenes),{}
        if lesson:
            name=short_name(script['term'])
            # A lesson opens on its hook and a moving picture. Older ones open on the word card.
            hook_first=bool(scenes[0].get('visual'))
            self.tags=[name if hook_first else 'WORD OF THE DAY']+[name]*(len(scenes)-1)
            if hook_first: self.kickers[0]='WORD OF THE DAY'
            self.notes={2:note_layer(scenes[2]['body'],'IN PLAIN WORDS',self.clay)}
            if self.reach:
                # One header, and the card stands in for the labels of its scene.
                self.tags,self.kickers=['']*len(scenes),['']*len(scenes)
                self.plan=[r for r in self.plan if r['scene']!=2 or r['kind']!='label']
            if not (self.reach and scenes[-1].get('checklist')): self.notes[len(scenes)-1]=note_layer(scenes[-1]['body'],'REMEMBER THIS',self.clay)
            self.art=lambda d,i,u:lesson_scene(d,script,i,u)
        else:
            from lesson_art import news_scene
            self.art=(lambda d,i,u:news_scene(d,script,i,u)) if extras.on('deep') else (lambda d,i,u:picture(d,scenes[i],u,news=True))
        if self.reach:
            # Before anything slow is drawn: no label may touch another, a badge or the edge of the safe area.
            notes=reach.clashes(self)
            for note in notes: print('  Label check:',note)
            if not notes: print('  Label check: no overlaps, all inside the safe area.')
            self.sheet=reach.sheet(script,self.words,self.timeline,self.turns,self.plan,self.soft)
        if self.style=='3d':
            try:
                self.poses3d=self.render3d()
            except Exception as e:
                print('3D rendering failed, so this Reel is drawn in 2D clay instead:',str(e)[:160] if isinstance(e,RuntimeError) else type(e).__name__)
                self.style='clay'
        if self.style!='3d':
            if self.clay and demo:
                from clay_art import library
                self.backs=[library(i) for i in range(len(scenes))]
            else:
                self.backs=[background(i,self.look,self.clay) for i in range(len(scenes))]
                self.look.turned=True
                self.backs2={i:background(i,self.look,self.clay) for i in self.alt}
                self.look.turned=False
        if lesson and extras.on('headline') and not self.reach:
            # With the reach extra the first frame belongs to the picture of what goes wrong.
            first=scenes[0]
            self.headline=headline_layer(first['heading'],first.get('punch'),'#ffd23f')
        # Two-line headings leave a lesson's taller pictures clear.
        self.titles=[title_layer(h,i,'' if self.reach else self.brand,self.tags[i],1 if self.reach and i else 2 if lesson or self.reach else 3,self.look,self.kickers[i],self.clay,compact=self.reach and i>0)
                     for i,h in enumerate(self.headings)]
        if hindi:
            self.subs=[captions(s['subtitle_hi'],caption_face) for s in scenes]
        else:
            self.captions=WordCaptions(self.words,self.timeline,self.punch,one=self.reach)
            # A soft dark fade behind the captions and Instagram's own text at the bottom, for contrast on any look.
            self.shade=Image.new('RGBA',(W,H-760))
            sd=ImageDraw.Draw(self.shade)
            for y in range(self.shade.height):
                sd.line([(0,y),(W,y)],fill=(16,24,26,round(165*smooth(y/self.shade.height))))

    def listen(self,i,ts):
        # What has been said by now decides which labels show.
        # The first scene's clock runs from .3 to 1 (see moment), so its turn is put on the same clock.
        STAGE['turns']={k:.3+.7*v if k==0 and not self.demo else v for k,v in self.turns.items()} if self.reach else {}
        if not self.reach: STAGE['heard']=None; return
        import reach
        STAGE['heard']={r['text'] for kind in ('label','check') for r in reach.visible(self.plan,i,ts,kind)}

    def dry(self,i,ts):
        # Draws a moment nowhere, to learn where its small texts stand.
        img=Image.new('RGB',(W,H))
        a,b=self.timeline[i],self.timeline[i+1]
        u=(ts-a)/max(.1,b-a)
        self.draw(ImageDraw.Draw(img),i,u if i or self.demo else .3+.7*u,ts)

    def second_half(self,i,ts):
        return i in self.alt and ts>=self.timeline[i]+self.turns[i]*(self.timeline[i+1]-self.timeline[i])

    def draw(self,d,i,u,ts=None):
        # One scene's picture at moment u, on any canvas: flat, clay, or the recorder that hands it to 3D.
        STAGE['look']=self.look
        self.listen(i,self.timeline[i]+u*(self.timeline[i+1]-self.timeline[i]) if ts is None else ts)
        # With the learner, the opening belongs to the learner's question and the robot answers at the end.
        STAGE['mascot']=self.demo or self.interop or i==len(self.scenes)-1 or (i==0 and not self.learner)
        # The learner takes the place of any chef in the opening picture.
        STAGE['hide_people']=self.learner and i==0
        if self.demo:
            from clay_art import library_art
            library_art(d,i,u)
        elif self.interop: interop_art(d,i,u)
        else: self.art(d,i,u)
        if self.learner and i==0:
            learner(Ink(d,168,724,1.36),u*4)

    def scene_art(self,img,i,u,ts=None):
        if self.demo and not self.clay: return demo_art(img,i,u)
        if self.clay:
            from clay import Clay
            d=Clay(img)
        else:
            d=ImageDraw.Draw(img)
        self.draw(d,i,u,ts)
        if self.clay: d.flush()

    def moment(self,i,ts):
        # Clay models move like stop motion, while the camera, the captions and the cuts stay smooth: fifteen poses
        # a second in 2D clay, twelve in 3D.
        start,end=self.timeline[i],self.timeline[i+1]
        if self.clay:
            # A longer Reel takes a few poses fewer each second, so rendering stays within the time before posting.
            # The talking scenes keep the quicker rate; the board's diagrams move well at eight poses a second.
            talks=i in (0,len(self.scenes)-1)
            rate=(POSES_3D if self.seconds<=36 else 10 if talks else 8) if self.style=='3d' else ART_FPS
            ts=max(start,math.floor(ts*rate+1e-6)/rate)
        u=clamp((ts-start)/(end-start))
        # The opening picture is already drawn in the very first frame: people decide in the first second.
        return u if i or self.demo else .3+.7*u

    def pose(self,i,ts):
        # The scene's set and models at this moment.
        u=self.moment(i,ts)
        if self.held[0]==(i,u): return self.held[1].copy()
        if self.style=='3d':
            img=self.pose3d(i,u)
        else:
            img=(self.backs2 if self.second_half(i,ts) else self.backs)[i].copy()
            self.scene_art(img,i,u,ts)
        if self.clay: self.held=((i,u),img.copy())
        return img

    def render3d(self):
        # Every pose the Reel will show, drawn once onto a recorder and rendered in 3D by Blender.
        import extras
        from scene3d import SIZE, Recorder, render, renderer
        if not renderer(): raise RuntimeError('no Blender Python (BLENDER_PYTHON) for 3D')
        scenes,frames,keys=[],[],{}
        for i in range(len(self.scenes)):
            if self.demo:
                scenes.append({'set':'library','library':i,'index':i})
            else:
                base,ink,_,_=self.look.palette(i)
                scenes.append({'set':'stage','wall':base,'ink':ink,'pattern':self.look.pattern,'index':i,'seed':24+i,
                               'centre':[(333,673),(250,655),(373,680),(385,665),(336,654)][i%5]})
        # The robot talks: its mouth follows the voice, shape by shape (lipsync.py).
        from lipsync import cues,shape_at
        # Hinglish isn't English, so Rhubarb listens without the text then.
        mouths=[] if self.demo else cues(self.audio,None if self.hinglish else ' '.join(sc['narration'] for sc in self.scenes))
        others={}
        for i in self.alt:
            # The same set with its wall in another shade, for the second half of the scene.
            self.look.turned=True; base,ink,_,_=self.look.palette(i); self.look.turned=False
            others[i]=len(scenes); scenes.append({**scenes[i],'wall':base,'ink':ink})
        def add(i,u,ts=None):
            if (i,u) in keys: return
            ops=[]
            if not self.demo:
                rec=Recorder(printed=extras.on('deep'))
                shape=shape_at(mouths,ts) if ts is not None else None
                # The learner asks the opening question; the robot says the rest.
                asking=self.learner and i==0
                STAGE['mouth']=None if asking else shape
                STAGE['learner_mouth']=shape if asking else None
                try:
                    self.draw(rec,i,u,ts)
                finally:
                    STAGE['mouth']=STAGE['learner_mouth']=None
                rec.flush()
                ops=rec.ops
            keys[(i,u)]=f'p{len(frames):04d}'
            frames.append({'key':keys[(i,u)],'scene':others[i] if ts is not None and self.second_half(i,ts) else i,'u':u,'ops':ops})
        for frame in range(math.ceil(self.seconds*FPS)):
            ts=frame/FPS
            i=min(len(self.scenes)-1,bisect.bisect_right(self.timeline,ts)-1)
            add(i,self.moment(i,ts),ts)
        add(0,self.cover_u)
        plan={'size':list(SIZE),'samples':int(os.getenv('REEL_3D_SAMPLES','3')),'frames':frames,'scenes':scenes}
        if not self.demo and os.getenv('REEL_3D_PROPS','on').strip().lower() not in ('off','false','no','0'):
            # Free CC0 props from Poly Haven at the sides of the set, a different few each day.
            import tempfile
            from props3d import fetch
            wanted=None
            if self.reach:
                import reach
                # Remade in clay and cut off by the edge, side pieces are hard to recognise, so they stay out unless asked for.
                wanted=reach.set_pieces(self.script) if os.getenv('REEL_SIDE_PIECES','off').strip().lower()=='on' else []
            # The morning and evening Reels used to share the day's props; now each takes the next ones in line.
            plan['props']=fetch(Path(tempfile.mkdtemp(prefix='props-')),turn=self.look.n if extras.on('deep') else None,
                                **({'count':2} if self.reach else {}),  # More drew the eye away from the board.
                                wanted=wanted)
            plan['props_seed']=self.look.n if extras.on('deep') else dt.date.today().toordinal()
        print(f'3D poses to render: {len(frames)}')
        folder=render(plan,timeout=float(os.getenv('REEL_3D_MINUTES','32'))*60)
        return folder,keys

    def pose3d(self,i,u):
        folder,keys=self.poses3d
        with Image.open(folder/f'{keys[(i,u)]}.png') as im:
            img=im.convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
        words=folder/f'{keys[(i,u)]}.json'
        if words.exists():
            d=ImageDraw.Draw(img)
            for w in json.loads(words.read_text()):
                d.text((w['x']*W,w['y']*H),w['text'],font=face(w['font'] or 'bold',max(8,round(w['size']))),fill=w['c'],anchor='mm')
        return img

    def close(self):
        # The rendered 3D poses are only needed until the video and cover are made.
        if self.poses3d:
            from scene3d import cleanup
            cleanup(self.poses3d[0])
            self.poses3d=None

    def frame(self,ts):
        i=min(len(self.scenes)-1,bisect.bisect_right(self.timeline,ts)-1)
        start=self.timeline[i]
        u=clamp((ts-start)/(self.timeline[i+1]-start))
        img=self.pose(i,ts)
        since=ts-start
        fade=None
        if self.soft:
            # Soft fades (Sumit's 23 Dec note: the cuts weren't smooth): the last picture dissolves into the next one,
            # at each new scene and at each halfway picture change.
            for at,before in [(start,i-1)]*(i>0)+[(w,i) for w in self.swaps if self.timeline[i]<w<self.timeline[i+1]]:
                if 0<=ts-at<FADE:
                    fade=smooth((ts-at)/FADE)
                    try:
                        last=(math.ceil(at*FPS)-1)/FPS
                        img=Image.blend(self.pose(before,last),self.pose(i,ts),fade)
                    except KeyError:
                        fade=None
                    break
        # The camera keeps moving: a steady push into every scene, a punch-in on each cut and a nudge on each key word.
        # In 3D the camera itself pushes in and drifts, so only the punches and nudges are added here. Soft fades
        # leave out the punches and nudges.
        z=1+(0 if self.style=='3d' else .07*smooth(u))
        if not self.soft:
            if i: z+=.11*(1-smooth(since/.3))
            for beat in self.beats:
                if 0<=ts-beat<.16: z+=.035*(1-(ts-beat)/.16)
            for swap in self.swaps:
                if 0<=ts-swap<.3: z+=.08*(1-smooth((ts-swap)/.3))
        if self.reach:
            img=self.framed(img,i,ts)
        else:
            img=zoom(img,z)
        d=ImageDraw.Draw(img)
        title=self.titles[i]
        if self.reach:
            self.badge(img,i,ts)
        if self.soft and i and since<FADE:
            # The old heading fades out as the new one fades in.
            # Old heading out over the first half, new one in over the second, so the two never overlap.
            old=faded(self.titles[i-1],1-ramp(since,0,FADE/2)); img.paste(old,(0,0),old)
            title=faded(title,ramp(since,FADE/2,FADE))
        if self.headline is not None and i==0 and ts<HEADLINE_END:
            # The big hook over the first two seconds, then the usual heading fades in.
            out=ramp(ts,HEADLINE_END-.35,HEADLINE_END)
            big=self.headline
            if ts<.18:
                big=zoom(big,1.06-.06*smooth(ts/.18),W/2,470)
            if out>0: img.paste(faded(title,out),(0,0),faded(title,out))
            big=faded(big,1-out)
            img.paste(big,(0,0),big)
        else:
            img.paste(title,(0,0),title)
        if not self.hindi: img.paste(self.shade,(0,H-self.shade.height),self.shade)
        if i in self.notes and u>.05:
            note=self.notes[i]
            bottom=880 if self.hindi else 822
            img.paste(note,(0,bottom-note.height+round(30*(1-ramp(u,.05,.11)))),note)
        if self.hindi:
            ends,layers=self.subs[i];cap=layers[min(len(layers)-1,bisect.bisect_left(ends,u))]
            # A full-bleed dark ink field gives English and Devanagari equal contrast.
            d.polygon([(0,918),(W,890),(W,H),(0,H)],fill=INK)
            d.line([(50,964),(95,964)],fill=ORANGE,width=5)
            img.paste(cap,(0,971),cap)
        else:
            shown=self.captions.at(ts)
            if shown:
                cap,at=shown
                img.paste(cap,at,cap)
        if i and since<.12 and not self.soft and not self.reach:
            # A quick flash on each cut.
            img=Image.blend(img,Image.new('RGB',(W,H),'#ffffff'),.42*(1-since/.12))
            d=ImageDraw.Draw(img)
        for swap in self.swaps*(not self.soft and not self.reach):
            if 0<=ts-swap<.1:
                img=Image.blend(img,Image.new('RGB',(W,H),'#ffffff'),.3*(1-(ts-swap)/.1))
                d=ImageDraw.Draw(img)
        # How much is left: a thin bar along the top, so viewers can see it's short.
        accent=self.look.palette(i)[3]
        d.rectangle((0,0,W,7),fill=INK)
        d.rectangle((0,0,round(W*clamp(ts/self.seconds)),7),fill=accent if not bright(self.look.palette(i)[0]) else ORANGE)
        return img

    def framed(self,img,i,ts):
        # Four framings take turns: a push in, a pull back, a closer view and a slow move sideways. They change with every new
        # picture and inside any picture that stays longer than five seconds; then the old framing eases into the new one.
        def view(n,at):
            a,b,move,_=self.shots[n]; p=clamp((at-a)/max(.1,b-a))
            return ((1+.075*smooth(p),W/2),(1.085-.07*smooth(p),W/2),(1.1+.02*p,W/2),(1.06,W/2+44*(p-.5)*(1 if n%8<4 else -1)))[move]
        n=max(0,bisect.bisect_right([a for a,_,_,_ in self.shots],ts+1e-6)-1)
        z,cx=view(n,ts); a,_,_,new=self.shots[n]
        if n and not new and ts-a<.5:
            z0,c0=view(n-1,a); p=smooth((ts-a)/.5); z,cx=z0+(z-z0)*p,c0+(cx-c0)*p
        for beat in self.beats:
            # A small nudge on the key word of a news scene.
            if not self.soft and 0<=ts-beat<.16: z+=.03*(1-(ts-beat)/.16)
        img=zoom(img,z,cx)
        since=ts-self.timeline[i]
        if self.soft: return img  # Lessons keep the soft fades Sumit asked for on 23 Dec.
        if i and since<WHIP:
            # A whip pan into each new scene, blurred along its way.
            p=1-(1-since/WHIP)**3
            before=zoom(self.pose(i-1,(math.ceil(self.timeline[i]*FPS)-1)/FPS),view(n-1,self.timeline[i])[0])
            strip=Image.new('RGB',(2*W,H)); strip.paste(before,(0,0)); strip.paste(img,(W,0))
            img=strip.crop((round(W*p),0,round(W*p)+W,H))
            blur=1+round(26*(1-p))
            if blur>1: img=img.resize((max(8,W//blur),H),Image.Resampling.BOX).resize((W,H),Image.Resampling.BILINEAR)
        for swap in self.swaps:
            if 0<=ts-swap<DISSOLVE and self.timeline[i]<swap<self.timeline[i+1]:
                k=max(0,bisect.bisect_right([a for a,_,_,_ in self.shots],swap-1e-3)-1); z0,c0=view(k,swap)
                img=Image.blend(zoom(self.pose(i,(math.ceil(swap*FPS)-1)/FPS),z0,c0),img,smooth((ts-swap)/DISSOLVE))
        return img

    def badge(self,img,i,ts):
        # The name or figure being said, as a badge under the header.
        import reach
        for r in reach.visible(self.plan,i,ts,'badge')[:1]:
            key=(r['text'],i)
            if key not in self.badges:
                text=r['text'].upper(); size=54; f=face('headline',size)
                while f.getlength(text)>420 and size>30: size-=2; f=face('headline',size)
                w=round(f.getlength(text))+56; layer=Image.new('RGBA',(w+12,size+44)); b=ImageDraw.Draw(layer)
                b.rounded_rectangle((6,10,w+6,size+40),radius=18,fill=(0,0,0,90))
                b.rounded_rectangle((3,3,w,size+32),radius=18,fill=ORANGE,outline=INK,width=4)
                b.text((w/2+1,size/2+17),text,font=f,anchor='mm',fill=INK)
                self.badges[key]=layer
            layer=self.badges[key]; age=ts-r['start']
            if age<.14:
                k=.75+.25*ease_back(age/.14); layer=layer.resize((max(1,round(layer.width*k)),max(1,round(layer.height*k))),Image.Resampling.BILINEAR)
            img.paste(layer,(round(341-layer.width/2),round(BADGE_Y-layer.height/2)),layer)

    def effects(self):
        # A whoosh into each cut and a pop on each scene's key word, unless it lands right on a cut.
        if self.soft: return []  # Soft fades come without the whooshes and pops.
        events=[(max(0.,c-.17),'whoosh') for c in self.timeline[1:-1]]+[(max(0.,c-.12),'whoosh') for c in self.swaps]
        for beat in self.beats:
            if all(abs(beat-c)>.35 for c in self.timeline[1:-1]): events.append((max(0.,beat-.02),'pop'))
        if self.reach:
            v=self.script['scenes'][0].get('visual')
            if isinstance(v,dict) and v.get('show')=='call': events.append((0.,'ring'))
            if isinstance(v,dict) and v.get('show')=='screen': events+=[(k*.11,'click') for k in range(5)]  # Keys tapping by themselves.
            busy=[t for t,_ in events]
            for r in self.plan:
                # A soft tap as each label, badge or tick comes on, unless another sound is there already.
                if r['start']>.1 and all(abs(r['start']-t)>.3 for t in busy): events.append((r['start'],'click')); busy.append(r['start'])
        return sorted(events)

    def cover(self,path):
        # The profile grid shows the middle three quarters of the height, so the hook and the picture sit inside it.
        if self.style=='3d':
            img=self.pose3d(0,self.cover_u)
        else:
            img=self.backs[0].copy()
            self.scene_art(img,0,self.cover_u)
        title=self.titles[0] if self.headline is None else self.headline
        if self.reach and self.script.get('cover'):
            # A cover of its own, for the person who might send the Reel to someone they care about.
            title=title_layer(str(self.script['cover'])[:60],0,'','',3,self.look,'',self.clay)
        img.paste(title,(0,40 if self.headline is None else 0),title)
        d=ImageDraw.Draw(img)
        label=('WORD OF THE DAY' if self.lesson else 'WORTH KNOWING' if self.script.get('spare') else 'TODAY IN AI')
        f=face('mono',24);width=f.getlength(label)
        d.rounded_rectangle((W/2-width/2-26,1010,W/2+width/2+26,1062),radius=26,fill=INK,outline=PAPER,width=3)
        d.text((W/2,1036),label,font=f,anchor='mm',fill=PAPER)
        img.resize((1080,1920),Image.Resampling.LANCZOS).convert('RGB').save(path,'JPEG',quality=90)


def animate(script,audio,video,seconds,demo=False,hindi=False,look=None):
    reel=Reel(script,audio,seconds,demo,hindi,look)
    track=Path(audio)
    mixed=track.with_name('voice-effects.wav')
    try:
        add_effects(track,mixed,reel.effects()); track=mixed
    except Exception as e:
        print('Sound effects skipped:',type(e).__name__)
    command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(FPS),'-i','pipe:0','-i',str(track),'-map','0:v','-map','1:a:0','-vf',
             'scale=1080:1920:flags=lanczos,format=yuv420p','-c:v','libx264','-threads','2',
             '-preset','veryfast','-crf','21','-c:a','aac','-ar','48000','-b:a','128k',
             '-shortest','-movflags','+faststart',str(video)]
    try:
        with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
            try:
                for frame in range(math.ceil(seconds*FPS)):
                    encoder.stdin.write(reel.frame(frame/FPS).tobytes())
            finally:
                encoder.stdin.close()
            if encoder.wait(): raise RuntimeError('Motion graphics encoder failed')
    finally:
        mixed.unlink(missing_ok=True)
    return reel
