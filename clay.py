"""The claymation look: every shape in a Reel is drawn as a piece of plasticine.

A piece is lit as a soft lump: its edges roll over like a rolled coil, the middle of a broad piece swells a little,
and its skin carries small lumps, grain and thumbprints. A key light comes from the top left. Each new piece casts a
contact shadow on the pieces already there, and when a picture is finished the whole model casts a softer shadow on
the set behind it. `Clay` stands in for ImageDraw.Draw, so the illustrations in motion.py and lesson_art.py are
drawn in clay by the same code that draws them flat. Everything runs locally with numpy and Pillow."""

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageColor, ImageDraw

LIGHT = np.array([-.42, -.60, .68]); LIGHT = LIGHT/np.linalg.norm(LIGHT)
HALF = LIGHT + (0, 0, 1); HALF = HALF/np.linalg.norm(HALF)
# How much a full shadow takes from red, green and blue: shadows keep some colour and lean a little cool.
TINT = np.array([.62, .62, .55], np.float32)
WARM = np.array([1, .97, .9], np.float32)
GAMMA = 2.2
DARK = '#18282b'  # The flat style's ink. Thick ink lines under coloured ones were outlines; clay has none.


@lru_cache(maxsize=2048)
def linear(color):
    """A colour as linear-light floats."""
    rgb = ImageColor.getrgb(color) if isinstance(color, str) else tuple(color)
    return np.array([(v/255)**GAMMA for v in rgb[:3]], np.float32)


@lru_cache(maxsize=2048)
def dark(color):
    try: rgb = ImageColor.getrgb(color) if isinstance(color, str) else tuple(color)
    except (ValueError, TypeError): return False
    return .299*rgb[0] + .587*rgb[1] + .114*rgb[2] < 52


def box(a, k, axis):
    # A running mean over 2k+1 pixels along one axis, with zeros beyond the edge.
    n = a.shape[axis]
    if axis == 0:
        p = np.zeros((n + 2*k + 1, a.shape[1]), np.float32); p[k + 1:k + 1 + n] = a
        c = np.cumsum(p, axis=0)
        return (c[2*k + 1:] - c[:n])/(2*k + 1)
    p = np.zeros((a.shape[0], n + 2*k + 1), np.float32); p[:, k + 1:k + 1 + n] = a
    c = np.cumsum(p, axis=1)
    return (c[:, 2*k + 1:] - c[:, :n])/(2*k + 1)


def blur(a, sigma):
    """Three running means along each axis: close to a Gaussian of this sigma, in float precision."""
    if sigma < .5: return a
    k = max(1, round((math.sqrt(1 + 4*sigma*sigma) - 1)/2))
    for axis in (0, 1):
        for _ in range(3): a = box(a, k, axis)
    return a


def shift(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    if abs(dx) >= w or abs(dy) >= h: return out
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


@lru_cache(maxsize=1)
def skin():
    """Tileable slopes of the clay's surface: broad hand-pressed lumps, and fine grain with thumbprints."""
    n = 512
    rng = np.random.default_rng(11)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n)))
    f[0, 0] = 1

    def noise(lo, hi, power):
        spectrum = (rng.standard_normal((n, n)) + 1j*rng.standard_normal((n, n)))*f**-power
        spectrum[(f < lo) | (f > hi)] = 0
        field = np.fft.ifft2(spectrum).real
        return field/field.std()

    lumps = noise(1/160, 1/20, 1.4)
    grain = noise(1/9, 1/2.4, .4)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    prints = np.zeros((n, n), np.float32)
    for _ in range(26):
        cx, cy = rng.uniform(0, n, 2)
        radius, turn, squash = rng.uniform(16, 30), rng.uniform(0, math.pi), rng.uniform(.55, .8)
        dx, dy = (xx - cx + n/2) % n - n/2, (yy - cy + n/2) % n - n/2
        a, b = dx*math.cos(turn) + dy*math.sin(turn), (dy*math.cos(turn) - dx*math.sin(turn))/squash
        r = np.hypot(a, b)
        prints += np.sin(r*2*math.pi/3.4)*np.clip(1 - (r/radius)**2, 0, 1)**2

    def slope(h):
        gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1))/2, (np.roll(h, -1, 0) - np.roll(h, 1, 0))/2
        s = math.sqrt(float((gx**2 + gy**2).mean())) + 1e-9
        return (gx/s).astype(np.float32), (gy/s).astype(np.float32)

    return slope(lumps), slope(grain + .8*prints)


def lit(mask, colour, r, relief=1., seed=0, gloss=1., texture=1.):
    """The colour of a clay piece covering `mask`, lit from the top left. `colour` is one colour or an image of
    colours (linear light). Returns sRGB floats."""
    h, w = mask.shape
    r = max(1., r)
    # Edges roll over like a coil; the middle of a broad piece swells a little.
    edge = np.clip(2*blur(mask, .5*r) - 1, 0, 1)
    height = np.sqrt(edge*(2 - edge))
    swell = blur(mask, min(36., max(2., .22*min(h, w))))
    z = height*(.55 + .45*swell)*(1.6*r*relief)
    gx, gy = np.zeros_like(z), np.zeros_like(z)
    gx[:, 1:-1] = (z[:, 2:] - z[:, :-2])*.5
    gy[1:-1] = (z[2:] - z[:-2])*.5
    (lx, ly), (fx, fy) = skin()
    n = lx.shape[0]
    iy, ix = (np.arange(h) + seed*61) % n, (np.arange(w) + seed*97) % n
    grid = np.ix_(iy, ix)
    bump = (.13*texture*relief)*edge
    nx = -gx + bump*(lx[grid] + .55*fx[grid])
    ny = -gy + bump*(ly[grid] + .55*fy[grid])
    inv = 1/np.sqrt(nx*nx + ny*ny + 1)
    diffuse = np.clip(((nx*LIGHT[0] + ny*LIGHT[1] + LIGHT[2])*inv + .3)/1.3, 0, 1)
    spec = (.17*gloss)*np.clip((nx*HALF[0] + ny*HALF[1] + HALF[2])*inv, 0, 1)**22
    base = colour if isinstance(colour, np.ndarray) and colour.ndim == 3 else linear(colour)[None, None, :]
    out = base*(.3 + .86*diffuse)[..., None] + spec[..., None]*WARM
    return np.clip(out, 0, 1)**(1/GAMMA)


class Clay:
    """Stands in for ImageDraw.Draw: each shape becomes a clay piece. flush() lays the finished model on the image."""

    clay = True

    def __init__(self, image, seed=0, far=(7, 12, 9., .3)):
        self.image, self.seed, self.far = image, seed, far
        self.w, self.h = image.size
        self.rgb = np.zeros((self.h, self.w, 3), np.float32)  # The pieces, premultiplied by their coverage.
        self.alpha = np.zeros((self.h, self.w), np.float32)
        self.touched, self.pending, self.count = None, None, 0
        self.scratch = ImageDraw.Draw(Image.new('L', (1, 1)))

    # ImageDraw's methods, as the illustrations call them.

    def polygon(self, xy, fill=None, outline=None, width=1):
        self.settle()
        pts = [tuple(p) for p in xy]
        if len(pts) < 3 or fill is None: return
        self.shape(pts, fill, lambda d, t: d.polygon(t(pts), fill=255))

    def ellipse(self, xy, fill=None, outline=None, width=1):
        self.settle()
        (x0, y0), (x1, y1) = self.corners(xy)
        if fill is not None:
            self.shape([(x0, y0), (x1, y1)], fill, lambda d, t: d.ellipse(t([(x0, y0), (x1, y1)]), fill=255))
        elif outline is not None and width:
            # A ring: a coil laid in a circle.
            self.shape([(x0, y0), (x1, y1)], outline, lambda d, t: d.ellipse(t([(x0, y0), (x1, y1)]), outline=255, width=max(1, round(2*width))),
                       r=width/2, relief=1 if width >= 5 else .6)

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1, **kw):
        self.settle()
        (x0, y0), (x1, y1) = self.corners(xy)
        if fill is not None:
            self.shape([(x0, y0), (x1, y1)], fill,
                       lambda d, t: d.rounded_rectangle(t([(x0, y0), (x1, y1)]), radius=2*radius, fill=255))
        elif outline is not None and width:
            self.shape([(x0, y0), (x1, y1)], outline,
                       lambda d, t: d.rounded_rectangle(t([(x0, y0), (x1, y1)]), radius=2*radius, outline=255, width=max(1, round(2*width))),
                       r=width/2, relief=1 if width >= 5 else .6)

    def rectangle(self, xy, fill=None, outline=None, width=1):
        self.rounded_rectangle(xy, 0, fill, outline, width)

    def line(self, xy, fill=None, width=0, joint=None):
        pts = [tuple(p) for p in xy]
        if self.pending:
            before, self.pending = self.pending, None
            if before[0] == pts and width < before[2]:
                # A dark casing under a coloured line was the flat style's outline: one coil of the colour.
                return self.coil(pts, fill, (before[2] + width)/2 + 1)
            self.coil(*before)
        if dark(fill) and width >= 6:
            self.pending = (pts, fill, width)
            return
        self.coil(pts, fill, width)

    def text(self, xy, text, fill=None, font=None, anchor=None, **kw):
        self.settle()
        if not str(text).strip(): return
        x0, y0, x1, y1 = self.scratch.textbbox(xy, text, font=font, anchor=anchor)
        size = getattr(font, 'size', 20)
        r = max(1., min(5., size*.065))
        self.shape([(x0, y0), (x1, y1)], fill, lambda d, t: d.text(t([xy])[0], text, fill=255, font=font, anchor=anchor),
                   r=r, relief=.75, scale=1)

    def point(self, xy, fill=None):
        pass

    # Clay.

    def shadow(self, x, y, rx, ry, strength=.5):
        """A soft shadow on the set, such as the ground under a standing figure. Pieces laid later cover it."""
        x0, y0 = max(int(x - 1.7*rx), 0), max(int(y - 3*ry), 0)
        x1, y1 = min(int(x + 1.7*rx) + 1, self.w), min(int(y + 3*ry) + 1, self.h)
        if x0 >= x1 or y0 >= y1: return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        s = strength*np.exp(-2.2*(((xx - x)/rx)**2 + ((yy - y)/ry)**2))
        under = np.asarray(self.image.crop((x0, y0, x1, y1)), np.float32)/255
        under[..., :3] *= 1 - s[..., None]*TINT
        self.image.paste(Image.fromarray(np.clip(under*255 + .5, 0, 255).astype(np.uint8)), (x0, y0))

    def settle(self):
        if self.pending:
            before, self.pending = self.pending, None
            self.coil(*before)

    def corners(self, xy):
        flat = [v for p in xy for v in (p if isinstance(p, (tuple, list)) else (p,))]
        x0, y0, x1, y1 = flat[:4]
        return (min(x0, x1), min(y0, y1)), (max(x0, x1), max(y0, y1))

    def coil(self, pts, fill, width):
        if fill is None or not width or not pts: return
        width = max(1., float(width))
        def draw(d, t):
            q = t(pts)
            if len(q) > 1: d.line(q, fill=255, width=max(1, round(2*width)), joint='curve')
            for x, y in (q[0], q[-1]):
                d.ellipse((x - width, y - width, x + width, y + width), fill=255)
        thin = width < 4
        self.shape(pts, fill, draw, r=width/2, relief=.45 if thin else 1., pad=width/2)

    def shape(self, pts, colour, draw, r=None, relief=1., pad=0., scale=2):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        bx0, by0, bx1, by1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
        span = min(bx1 - bx0, by1 - by0)
        if r is None: r = min(12., max(1.5, .2*span))
        # Big slabs are smoothed flat by hand; small pieces keep every lump and print.
        texture = min(1., max(.35, 150/max(span, 1.)))
        m = int(3*(1.2 + .3*r) + 2 + .4*r) + 3
        x0, y0 = math.floor(bx0) - m, math.floor(by0) - m
        x1, y1 = math.ceil(bx1) + m, math.ceil(by1) + m
        if x1 <= 0 or y1 <= 0 or x0 >= self.w or y0 >= self.h: return
        if (x1 - x0)*(y1 - y0) > 4*self.w*self.h: return
        im = Image.new('L', (scale*(x1 - x0), scale*(y1 - y0)))
        draw(ImageDraw.Draw(im), lambda q: [(scale*(x - x0), scale*(y - y0)) for x, y in q])
        if scale > 1: im = im.reduce(scale)
        mask = np.asarray(im, np.float32)/255
        if mask.max() < .02: return
        self.lay(x0, y0, mask, colour, r, relief, texture=texture)

    def lay(self, x0, y0, mask, colour, r, relief=1., seed=None, texture=1.):
        """Light a piece whose coverage `mask` starts at pixel (x0, y0) and lay it over the pieces so far."""
        self.count += 1
        seed = self.seed*7 + self.count if seed is None else seed
        colour = DARK_CLAY if isinstance(colour, str) and colour.lower() == DARK else colour
        h, w = mask.shape
        col = lit(mask, colour, r, relief, seed, texture=texture)
        # Its contact shadow on the pieces underneath.
        sx, sy = round(1 + .22*r), round(2 + .38*r)
        S = shift(blur(mask, 1.2 + .3*r)*.45, sx, sy)
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, self.w), min(y0 + h, self.h)
        if X0 >= X1 or Y0 >= Y1: return
        c = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
        rgb, alpha = self.rgb[Y0:Y1, X0:X1], self.alpha[Y0:Y1, X0:X1]
        a = mask[c][..., None]
        rgb *= 1 - S[c][..., None]*TINT
        rgb *= 1 - a
        rgb += col[c]*a
        alpha *= 1 - mask[c]
        alpha += mask[c]
        t = self.touched
        self.touched = (X0, Y0, X1, Y1) if t is None else (min(t[0], X0), min(t[1], Y0), max(t[2], X1), max(t[3], Y1))

    def paste(self, sprite, x, y, contact=None):
        """Lay a finished, already lit clay sprite (RGBA) over the pieces so far, such as a desk in front of them."""
        self.settle()
        arr = np.asarray(sprite, np.float32)/255
        h, w = arr.shape[:2]
        x0, y0 = int(round(x)), int(round(y))
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, self.w), min(y0 + h, self.h)
        if X0 >= X1 or Y0 >= Y1: return
        c = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
        a = arr[..., 3]
        rgb, alpha = self.rgb[Y0:Y1, X0:X1], self.alpha[Y0:Y1, X0:X1]
        if contact:
            dx, dy, sigma, strength = contact
            rgb *= 1 - (shift(blur(a, sigma), dx, dy)*strength)[c][..., None]*TINT
        aa = a[c][..., None]
        rgb *= 1 - aa
        rgb += arr[..., :3][c]*aa
        alpha *= 1 - a[c]
        alpha += a[c]
        t = self.touched
        self.touched = (X0, Y0, X1, Y1) if t is None else (min(t[0], X0), min(t[1], Y0), max(t[2], X1), max(t[3], Y1))

    def flush(self, far=None):
        """Lay the model on the image, with its softer shadow on the set behind."""
        self.settle()
        if self.touched is None: return
        dx, dy, sigma, strength = self.far if far is None else far
        m = int(3*sigma) + max(abs(dx), abs(dy)) + 2
        t = self.touched
        x0, y0, x1, y1 = max(t[0] - m, 0), max(t[1] - m, 0), min(t[2] + m, self.w), min(t[3] + m, self.h)
        A = self.alpha[y0:y1, x0:x1]
        F = shift(blur(A, sigma), dx, dy)*strength if strength else np.zeros_like(A)
        under = np.asarray(self.image.crop((x0, y0, x1, y1)), np.float32)/255
        cover = A[..., None]
        if self.image.mode == 'RGBA':
            ua = under[..., 3:]; up = under[..., :3]*ua
            fa = F[..., None]
            up = up*(1 - fa) + .07*fa; ua = ua + fa*(1 - ua)
            op = self.rgb[y0:y1, x0:x1] + up*(1 - cover)
            oa = cover + ua*(1 - cover)
            out = np.concatenate([op/np.maximum(oa, 1e-6), oa], axis=2)
        else:
            out = self.rgb[y0:y1, x0:x1] + under*(1 - F[..., None]*TINT)*(1 - cover)
        self.image.paste(Image.fromarray(np.clip(out*255 + .5, 0, 255).astype(np.uint8)), (x0, y0))
        self.rgb[y0:y1, x0:x1] = 0
        self.alpha[y0:y1, x0:x1] = 0
        self.touched = None


DARK_CLAY = '#2f3b3e'  # Ink becomes charcoal clay: a pure near-black piece would read as a hole.


def clayify(layer, r=4., relief=1., contact=(2, 4, 2.5, .5), seed=3):
    """Turn a flat RGBA layer, such as a heading, into raised clay with its own soft shadow."""
    arr = np.asarray(layer, np.float32)/255
    a = arr[..., 3]
    if a.max() < .02: return layer
    colour = np.clip(arr[..., :3], 0, 1)**GAMMA
    col = lit(a, colour, r, relief, seed, texture=.5)
    dx, dy, sigma, strength = contact
    S = shift(blur(a, sigma), dx, dy)*strength
    sa = S*(1 - a)
    out_a = a + sa
    out = (col*a[..., None] + .06*sa[..., None])/np.maximum(out_a, 1e-6)[..., None]
    rgba = np.concatenate([out, out_a[..., None]], axis=2)
    return Image.fromarray(np.clip(rgba*255 + .5, 0, 255).astype(np.uint8))
