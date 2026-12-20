"""A trending Instagram song under the narration.

Meta's Instagram Audio API lists the songs trending on Instagram that may be used by apps, and Instagram itself adds
the chosen song when the Reel is posted, at the volume asked for, with the song named on the Reel. The song is never
part of the video file, so the preview and YouTube have the narration only.
https://developers.facebook.com/docs/instagram-platform/content-publishing/audio-api/
"""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata

RECENT = 14  # Songs of the last week of Reels are not repeated.
DEFAULT_VOLUME = 30  # The owner asked for the song at about 30%, so the voice sits clearly on top.

# Only international hits, never regional songs: Instagram's trending list for an Indian account is mostly regional
# music, so a song is used only when it is by one of these artists. Dance and electronic acts come first, because
# their songs leave long stretches without singing, which keeps the narration clear.
DANCE_ARTISTS = ['Alan Walker', 'Kygo', 'Marshmello', 'Avicii', 'David Guetta', 'Calvin Harris', 'Martin Garrix',
                 'Tiesto', 'The Chainsmokers', 'Zedd', 'Alesso', 'Robin Schulz', 'Purple Disco Machine', 'Fred again',
                 'Swedish House Mafia', 'Clean Bandit', 'Galantis', 'Jonas Blue', 'Lost Frequencies', 'Major Lazer']
POP_ARTISTS = ['Dua Lipa', 'The Weeknd', 'Imagine Dragons', 'OneRepublic', 'Coldplay', 'Bruno Mars', 'Ed Sheeran',
               'Sabrina Carpenter', 'Lady Gaga', 'Benson Boone', 'Billie Eilish', 'Taylor Swift', 'Harry Styles',
               'Miley Cyrus', 'Justin Bieber', 'Teddy Swims', 'Tate McRae', 'Charli xcx', 'Rose', 'Post Malone']
SEARCHES = 8  # Artist searches per Reel, after the trending list, so the pick stays quick.

# Words that mark a regional or film song even when the artist matches, such as a Bollywood remix.
REGIONAL = re.compile(r'\b(hindi|punjabi|bollywood|bhojpuri|haryanvi|tamil|telugu|kannada|malayalam|marathi|bengali|'
                      r'gujarati|rajasthani|desi|garba|bhangra|from\s+["“])', re.I)


def volume():
    # How loud the song is under the narration, 0 to 100; the narration stays at 100.
    try:
        return max(0, min(100, int(os.getenv('MUSIC_VOLUME', str(DEFAULT_VOLUME)) or DEFAULT_VOLUME)))
    except ValueError:
        return DEFAULT_VOLUME


def switched_off():
    return os.getenv('IG_MUSIC', 'on').strip().lower() in ('off', 'false', 'no', '0')


def clean(value, limit):
    text = ''.join(ch for ch in ' '.join(str(value or '').split()) if ch.isprintable())
    return re.sub(r'[`<>\[\]|*#@]', '', text.replace('_', ' '))[:limit]


def recent_songs(published):
    return {str((p.get('music') or {}).get('audio_id')) for p in published[-RECENT:]}


def plain(text):
    # Lower case without accents, so "Tiësto" matches "Tiesto" and "ROSÉ" matches "Rose".
    text = unicodedata.normalize('NFKD', str(text or ''))
    return ' '.join(''.join(ch for ch in text if not unicodedata.combining(ch)).lower().split())


def latin_only(text):
    # Regional songs are often titled in Devanagari or another Indian script.
    return all(not ch.isalpha() or unicodedata.name(ch, '').startswith('LATIN') for ch in str(text or ''))


def international_artist(artist):
    # Whole-word match against the list, so "Rose" doesn't match "Roseanne".
    name = plain(artist)
    for known in DANCE_ARTISTS + POP_ARTISTS:
        if re.search(r'(^|[^a-z])' + re.escape(plain(known)) + r'($|[^a-z])', name): return known
    return ''


def international(track):
    title, artist = track.get('title'), track.get('display_artist')
    return (bool(international_artist(artist)) and latin_only(title) and latin_only(artist)
            and not REGIONAL.search(f'{title} {artist}'))


def ffmpeg_binary():
    found = shutil.which('ffmpeg')
    if found: return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return ''


def quiet_start(url, fetch):
    """True when the song's preview opens quietly, which makes the music seem to start late under the Reel.

    Instagram's API has no setting for where the song starts, so songs whose clip opens with silence or a soft intro are
    skipped. When the preview can't be checked, the song is not held back."""
    ffmpeg = ffmpeg_binary()
    if not ffmpeg or not re.fullmatch(r'https://[\w.-]+/\S+', str(url or '')): return False
    try:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'preview')
            data = fetch(url)
            if not data: return False
            with open(path, 'wb') as f: f.write(data)
            levels = []
            for start, length in (('0', '1.2'), ('0', '20')):
                out = subprocess.run([ffmpeg, '-hide_banner', '-nostats', '-ss', start, '-t', length, '-i', path,
                                      '-vn', '-af', 'volumedetect', '-f', 'null', '-'],
                                     capture_output=True, text=True, timeout=60).stderr
                found = re.search(r'mean_volume:\s*(-?[\d.]+|-inf) dB', out)
                if not found: return False
                levels.append(-120.0 if found.group(1) == '-inf' else float(found.group(1)))
    except Exception:
        return False
    opening, whole = levels
    # Quiet when the first second is nearly silent, or much softer than the clip as a whole.
    return opening < -35 or opening < whole - 9


def download(url, limit=8_000_000):
    import requests
    with requests.get(url, stream=True, timeout=20) as r:
        if r.status_code != 200: return b''
        data = b''
        for chunk in r.iter_content(65536):
            data += chunk
            if len(data) > limit: return b''
        return data


def searches(query=''):
    # The owner's own search when set, otherwise what's trending, then the artists, a different order each Reel.
    if query: return [query[:60]]
    stamp = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    turn = stamp.toordinal() * 2 + (stamp.hour >= 12)
    dance = DANCE_ARTISTS[turn % len(DANCE_ARTISTS):] + DANCE_ARTISTS[:turn % len(DANCE_ARTISTS)]
    pop = POP_ARTISTS[turn % len(POP_ARTISTS):] + POP_ARTISTS[:turn % len(POP_ARTISTS)]
    return [''] + dance[:SEARCHES - 2] + pop[:2]


def pick(graph, token, ig_user, published, query='', fetch=download):
    """An international hit not used lately whose clip starts strongly: {'audio_id', 'title', 'artist', 'link'}, or
    {'none': reason}."""
    if switched_off(): return {'none': 'music is switched off (IG_MUSIC)'}
    used = recent_songs(published)
    skipped = {'regional or not on the list': 0, 'quiet start': 0}
    errors = []
    for search in searches(query):
        params = {'audio_type': 'music', 'user_id': ig_user}
        if search: params['search_query'] = search
        try:
            data = graph('GET', 'ig_audio', token, params)
        except RuntimeError as e:
            errors.append(clean(e, 90)); continue
        except ValueError:
            errors.append('unreadable answer'); continue
        if not isinstance(data, dict): continue
        tracks = data.get('audio') if isinstance(data.get('audio'), list) else data.get('data')
        tracks = tracks if isinstance(tracks, list) else []
        # The log shows what each search found, so the artist list can be tuned.
        print(f"Search {clean(search, 40) or 'trending'}: {len(tracks)} songs, e.g. "
              + '; '.join(clean(t.get('display_artist'), 30) + ' - ' + clean(t.get('title'), 30)
                          for t in tracks[:4] if isinstance(t, dict)))
        for track in tracks:
            if not isinstance(track, dict): continue
            audio_id = str(track.get('audio_id') or track.get('id') or '')
            if not re.fullmatch(r'\d{5,30}', audio_id) or audio_id in used: continue
            length = track.get('duration_in_ms')
            if isinstance(length, (int, float)) and length < 15000: continue
            if not international(track):
                skipped['regional or not on the list'] += 1; continue
            if quiet_start(track.get('download_url'), fetch):
                skipped['quiet start'] += 1; used.add(audio_id); continue
            link = str(track.get('on_platform_audio_preview_link') or '')
            if not re.fullmatch(r'https://(www\.)?instagram\.com/[\w./?=&%-]+', link): link = ''
            print('Songs skipped:', ', '.join(f'{n} {why}' for why, n in skipped.items()))
            return {'audio_id': audio_id, 'title': clean(track.get('title'), 80) or 'Untitled',
                    'artist': clean(track.get('display_artist'), 60), 'link': link}
    if errors and len(errors) == len(searches(query)):
        return {'none': 'Instagram music search unavailable (' + errors[0] + ')'}
    return {'none': 'Instagram returned no new international hit that starts strongly ('
            + ', '.join(f'{n} {why}' for why, n in skipped.items()) + ' skipped)'}


def chosen(text):
    """The song from the music job's output, if it is a usable choice."""
    try:
        music = json.loads(text or '{}')
    except ValueError:
        return None
    if isinstance(music, dict) and re.fullmatch(r'\d{5,30}', str(music.get('audio_id', ''))):
        link = str(music.get('link') or '')
        return {'audio_id': str(music['audio_id']), 'title': clean(music.get('title'), 80) or 'Untitled',
                'artist': clean(music.get('artist'), 60),
                'link': link if re.fullmatch(r'https://(www\.)?instagram\.com/[\w./?=&%-]+', link) else ''}
    return None


def configuration(music):
    return json.dumps({'audio_id': music['audio_id'], 'audio_volume': volume(), 'video_volume': 100})


def describe(music):
    if not music: return ''
    by = f" by {music['artist']}" if music.get('artist') else ''
    return f"“{music['title']}”{by}"
