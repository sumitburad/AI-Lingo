"""Free 3D props for the 3D clay sets, from Poly Haven (https://polyhaven.com), whose models are all CC0.

A few small models are chosen for each Reel, a different set each day, and downloaded as glTF geometry only: the
renderer remakes them in clay in the Reel's colours, so their textures are not needed. They stand at the sides of
the set, like props on a stop-motion table, so every Reel gets a different-looking studio. Nothing here can stop a
Reel: if Poly Haven can't be reached or a model is unusable, the Reel is made without that prop."""

import datetime as dt
import hashlib
import json
import random
import re
from pathlib import Path

API = 'https://api.polyhaven.com'
HEADERS = {'User-Agent': 'AI-Lingo-reels/1.0 (open-source Reel renderer)'}
PROPS = 4  # Two for each side of the set, swapped between scenes.
MAX_BYTES = 12_000_000  # Geometry per model, so a dense scan can't slow the render.
MAX_POLYS = 80_000
# Small things that read well at toy size. Matched against Poly Haven's categories and tags.
WANTED = ('decorative', 'plant', 'potted', 'lamp', 'lighting', 'office', 'stationery', 'food', 'fruit', 'kitchen',
          'toy', 'book', 'clock', 'vase', 'mug', 'cup', 'chair', 'stool', 'electronics', 'camera', 'radio',
          'speaker', 'globe', 'tool')
UNWANTED = ('building', 'vehicle', 'car', 'truck', 'architecture', 'weapon', 'gun', 'rock', 'terrain', 'cliff',
            'tree', 'scan', 'debris', 'trash', 'skull')


def fits(info):
    words = ' '.join(str(w).lower() for w in list(info.get('categories') or []) + list(info.get('tags') or []))
    if any(re.search(r'\b' + w, words) for w in UNWANTED): return False
    if not any(re.search(r'\b' + w, words) for w in WANTED): return False
    polys = info.get('polycount')
    return not isinstance(polys, (int, float)) or polys <= MAX_POLYS


def get(session, url, timeout=30, limit=MAX_BYTES):
    r = session.get(url, headers=HEADERS, timeout=timeout, stream=True)
    r.raise_for_status()
    data = b''
    for chunk in r.iter_content(65536):
        data += chunk
        if len(data) > limit: raise ValueError('too large')
    return data


def geometry_only(gltf):
    # The renderer makes every surface clay, so textures and images are dropped and nothing points at them.
    for key in ('images', 'textures', 'samplers'): gltf.pop(key, None)
    for m in gltf.get('materials') or []:
        pbr = m.get('pbrMetallicRoughness') or {}
        for key in ('baseColorTexture', 'metallicRoughnessTexture'): pbr.pop(key, None)
        for key in ('normalTexture', 'occlusionTexture', 'emissiveTexture'): m.pop(key, None)
        m.pop('extensions', None)
    for key in ('extensionsUsed', 'extensionsRequired'):
        if key in gltf:
            gltf[key] = [e for e in gltf[key] if not e.startswith('KHR_texture') and e != 'KHR_materials_variants']
    return gltf


def download(session, slug, folder):
    files = session.get(f'{API}/files/{slug}', headers=HEADERS, timeout=30).json()
    entry = files['gltf']['1k']['gltf']
    gltf = json.loads(get(session, entry['url']))
    buffers = [b.get('uri', '') for b in gltf.get('buffers') or []]
    if not buffers or any(not re.fullmatch(r'[\w./-]+\.bin', u) or '..' in u for u in buffers):
        raise ValueError('unexpected buffers')
    out = folder/slug
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    for uri in buffers:
        part = entry.get('include', {}).get(uri)
        if not part: raise ValueError('buffer not listed')
        data = get(session, part['url'])
        total += len(data)
        if total > MAX_BYTES: raise ValueError('too large')
        if part.get('md5') and hashlib.md5(data).hexdigest() != part['md5']: raise ValueError('checksum mismatch')
        (out/uri).parent.mkdir(parents=True, exist_ok=True)
        (out/uri).write_bytes(data)
    path = out/f'{slug}.gltf'
    path.write_text(json.dumps(geometry_only(gltf)))
    return path


def allowed(slug, info, wanted):
    """Which of the wanted words is in the model's own name, by whole words, or '' (reach.set_pieces)."""
    from reach import NEVER_ON_SET
    words = set(re.findall(r'[a-z]+', (slug + ' ' + str(info.get('name', ''))).lower().replace('_', ' ')))
    polys = info.get('polycount')
    if words & NEVER_ON_SET or isinstance(polys, (int, float)) and polys > MAX_POLYS: return ''
    return next((w for w in wanted if w in words), '')


def choose(models, day, count=PROPS, turn=None, wanted=None):
    slugs = sorted(s for s, info in models.items() if isinstance(info, dict) and (allowed(s, info, wanted) if wanted is not None else fits(info)))
    if turn is not None and slugs:
        # Every Reel takes the next few from one long shuffled line, so a prop returns only after all the others.
        random.Random('ai-lingo-props').shuffle(slugs)
        start = turn*count % len(slugs)
        return (slugs[start:] + slugs[:start])[:count * 3 if wanted is None else None]
    rng = random.Random(f'ai-lingo-props-{day}')
    rng.shuffle(slugs)
    return slugs[:count * 3 if wanted is None else None]  # Spares, in case some can't be used.


def fetch(folder, day=None, count=PROPS, turn=None, wanted=None):
    """[{'path', 'name'}] for this Reel's props; empty if none could be had."""
    import requests
    day = day or dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
    folder = Path(folder)
    props, kinds = [], set()
    if wanted is not None and not wanted:
        print('Nothing on the list for the set belongs to this story, so its sides stay clear.')
        return props
    try:
        with requests.Session() as session:
            models = session.get(f'{API}/assets', params={'type': 'models'}, headers=HEADERS, timeout=30).json()
            for slug in choose(models, day, count, turn, wanted):
                if len(props) == count: break
                if not re.fullmatch(r'[a-z0-9_]+', slug): continue
                kind = allowed(slug, models[slug], wanted) if wanted is not None else slug
                if kind in kinds: continue  # One of a kind: not two laptops.
                try:
                    props.append({'path': str(download(session, slug, folder)), 'name': str(models[slug].get('name') or slug)[:60]}); kinds.add(kind)
                except Exception as e:
                    print('Prop skipped:', slug, type(e).__name__)
    except Exception as e:
        print('No props from Poly Haven this time:', type(e).__name__)
    if wanted and not props: print('No free model for:', ', '.join(wanted)+'; the sides of the set stay clear.')
    if props: print('3D props (Poly Haven, CC0):', ', '.join(p['name'] for p in props))
    return props
