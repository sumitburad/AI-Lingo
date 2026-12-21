"""Mouth shapes for the clay robot, from the voice, with Rhubarb Lip Sync (free, MIT licence).

Rhubarb listens to the narration, helped by its text, and gives a mouth shape for each moment: A (closed, as for
M, B and P), B (slightly open), C (open), D (wide open), E (rounded), F (puckered, as for OO and W), G (F and V),
H (L) and X (at rest). The 3D robot shapes its mouth to match, so it talks in time with the voice. If Rhubarb isn't
installed or fails, the robot keeps its usual smile."""

import bisect
import json
import os
import subprocess
import tempfile
from pathlib import Path


def binary():
    path = os.getenv('RHUBARB', '').strip()
    return path if path and Path(path).is_file() and os.access(path, os.X_OK) else None


def cues(audio, text, timeout=240):
    """[(start seconds, shape)] for the voice track, or [] when lip sync isn't available."""
    rhubarb = binary()
    if not rhubarb: return []
    try:
        with tempfile.TemporaryDirectory() as folder:
            dialog = Path(folder)/'dialog.txt'
            dialog.write_text(' '.join(str(text).split()))
            out = Path(folder)/'cues.json'
            subprocess.run([rhubarb, '-q', '-f', 'json', '-d', str(dialog), '-o', str(out), str(audio)],
                           check=True, timeout=timeout, capture_output=True)
            data = json.loads(out.read_text())
        found = [(float(c['start']), str(c['value'])) for c in data.get('mouthCues', [])
                 if str(c.get('value')) in 'ABCDEFGHX' and len(str(c.get('value'))) == 1]
        print(f'Lip sync: {len(found)} mouth shapes')
        return sorted(found)
    except Exception as e:
        print('Lip sync skipped:', type(e).__name__)
        return []


def shape_at(found, seconds):
    """The mouth shape at a moment, or None at rest."""
    if not found: return None
    j = bisect.bisect_right([start for start, _ in found], seconds) - 1
    shape = found[j][1] if j >= 0 else 'X'
    return None if shape == 'X' else shape
