"""Hand a Reel's pictures to the 3D renderer (render3d.py, run by a Python with Blender's bpy module).

Every stop-motion pose is drawn once by the same illustration code as the flat and clay looks, onto a Recorder
that keeps the shapes instead of painting them. The shapes, each scene's set and the camera's moves go into a plan
that render3d.py turns into clay models and renders. If Blender is missing or fails, the Reel is drawn in 2D clay
instead, so a post is never lost to the 3D step."""

import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw

RENDERER = Path(__file__).with_name('render3d.py')
SIZE = (480, 854)  # Rendered, then scaled up under the crisp overlays; soft clay keeps well.
POSES = 12  # Poses a second, like stop motion on twos at 24 frames.


class Recorder:
    """Stands in for ImageDraw.Draw and keeps each shape for the 3D renderer."""

    clay = True  # The illustrations leave out flat outlines and hard shadows, as for clay.
    is3d = True

    def __init__(self, printed=False):
        # Printed words are laid over the render crisply; small raised letters blur at this size.
        self.ops, self.pending, self.printed = [], None, printed
        self.scratch = ImageDraw.Draw(Image.new('L', (1, 1)))

    def add(self, op):
        self.settle()
        self.ops.append(op)

    def settle(self):
        if self.pending:
            pts, fill, width = self.pending
            self.pending = None
            self.ops.append({'op': 'coil', 'pts': pts, 'w': width, 'c': fill})

    def polygon(self, xy, fill=None, outline=None, width=1):
        if fill is not None: self.add({'op': 'poly', 'pts': [list(map(float, p)) for p in xy], 'c': fill})

    def ellipse(self, xy, fill=None, outline=None, width=1):
        box = corners(xy)
        if fill is not None: self.add({'op': 'oval', 'box': box, 'c': fill})
        elif outline is not None and width: self.add({'op': 'ring', 'box': box, 'w': float(width), 'c': outline})

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1, **kw):
        box = corners(xy)
        if fill is not None: self.add({'op': 'rrect', 'box': box, 'r': float(radius), 'c': fill})
        elif outline is not None and width:
            self.add({'op': 'rring', 'box': box, 'r': float(radius), 'w': float(width), 'c': outline})

    def rectangle(self, xy, fill=None, outline=None, width=1):
        self.rounded_rectangle(xy, 0, fill, outline, width)

    def line(self, xy, fill=None, width=0, joint=None):
        from clay import dark
        pts = [[float(p[0]), float(p[1])] for p in xy]
        if self.pending:
            before, self.pending = self.pending, None
            if before[0] == pts and width < before[2]:
                # A dark casing under a coloured line was the flat style's outline: one coil of the colour.
                self.ops.append({'op': 'coil', 'pts': pts, 'w': (before[2] + width)/2 + 1, 'c': fill})
                return
            self.ops.append({'op': 'coil', 'pts': before[0], 'w': before[2], 'c': before[1]})
        if fill is None or not width or len(pts) < 1: return
        if dark(fill) and width >= 6:
            self.pending = (pts, fill, float(width))
            return
        self.ops.append({'op': 'coil', 'pts': pts, 'w': float(width), 'c': fill})

    def text(self, xy, text, fill=None, font=None, anchor=None, **kw):
        if not str(text).strip(): return
        box = list(self.scratch.textbbox(xy, text, font=font, anchor=anchor))
        self.add({'op': 'text', 'text': str(text), 'box': box, 'size': float(getattr(font, 'size', 20)),
                  'font': getattr(font, 'path', None), 'anchor': anchor or 'la', 'c': fill,
                  **({'print': True} if self.printed else {})})

    def robot(self, x, y, s, t=0., glance=0., unsure=False, mouth=None):
        self.add({'op': 'robot', 'x': x, 'y': y, 's': s, 't': t, 'glance': glance, 'unsure': unsure, 'mouth': mouth})

    def learner(self, x, y, s, t=0., asking=True, mouth=None):
        self.add({'op': 'learner', 'x': x, 'y': y, 's': s, 't': t, 'asking': asking, 'mouth': mouth})

    def shadow(self, *a, **k):
        pass  # Real shadows fall in 3D.

    def point(self, *a, **k):
        pass

    def paste(self, *a, **k):
        pass

    def flush(self):
        self.settle()


def corners(xy):
    flat = [float(v) for p in xy for v in (p if isinstance(p, (tuple, list)) else (p,))]
    x0, y0, x1, y1 = flat[:4]
    return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]


def renderer():
    """The Python that has Blender's bpy module, or None."""
    path = os.getenv('BLENDER_PYTHON', '').strip()
    return path if path and Path(path).exists() else None


def render(plan, timeout):
    """Render every pose in the plan; returns the folder of PNGs named by pose key."""
    python = renderer()
    if not python: raise RuntimeError('no Blender Python (BLENDER_PYTHON) for 3D')
    work = Path(tempfile.mkdtemp(prefix='reel3d-'))
    (work/'plan.json').write_text(json.dumps(plan))
    started = time.time()
    with subprocess.Popen([python, str(RENDERER), str(work/'plan.json'), str(work/'frames')],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
        try:
            for line in proc.stdout:
                if line.startswith('3D frame') or 'Error' in line or 'Traceback' in line:
                    print(line.rstrip(), flush=True)
                if time.time() - started > timeout:
                    proc.kill()
                    raise RuntimeError(f'3D rendering took over {timeout//60:.0f} minutes')
        finally:
            if proc.poll() is None: proc.kill()
        if proc.wait(): raise RuntimeError(f'3D renderer exited with {proc.returncode}')
    missing = [f['key'] for f in plan['frames'] if not (work/'frames'/f'{f["key"]}.png').exists()]
    if missing: raise RuntimeError(f'3D renderer left out {len(missing)} poses')
    print(f'3D poses rendered: {len(plan["frames"])} in {time.time() - started:.0f} s')
    return work/'frames'


def cleanup(folder):
    if folder: shutil.rmtree(Path(folder).parent, ignore_errors=True)
