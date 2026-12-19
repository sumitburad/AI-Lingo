"""A trending Instagram song under the narration.

Meta's Instagram Audio API lists the songs trending on Instagram that may be used by apps, and Instagram itself adds
the chosen song when the Reel is posted, at the volume asked for, with the song named on the Reel. The song is never
part of the video file, so the preview and YouTube have the narration only.
https://developers.facebook.com/docs/instagram-platform/content-publishing/audio-api/
"""

import json
import os
import re

RECENT = 14  # Songs of the last week of Reels are not repeated.


def volume():
    # How loud the song is under the narration, 0 to 100; the narration stays at 100.
    try:
        return max(0, min(100, int(os.getenv('MUSIC_VOLUME', '40') or 40)))
    except ValueError:
        return 40


def switched_off():
    return os.getenv('IG_MUSIC', 'on').strip().lower() in ('off', 'false', 'no', '0')


def clean(value, limit):
    text = ''.join(ch for ch in ' '.join(str(value or '').split()) if ch.isprintable())
    return re.sub(r'[`<>\[\]|*#@]', '', text.replace('_', ' '))[:limit]


def recent_songs(published):
    return {str((p.get('music') or {}).get('audio_id')) for p in published[-RECENT:]}


def pick(graph, token, ig_user, published, query=''):
    """The most trending song not used lately: {'audio_id', 'title', 'artist', 'link'}, or {'none': reason}."""
    if switched_off(): return {'none': 'music is switched off (IG_MUSIC)'}
    params = {'audio_type': 'music', 'user_id': ig_user}
    if query: params['search_query'] = query[:60]
    try:
        data = graph('GET', 'ig_audio', token, params)
    except RuntimeError as e:
        return {'none': 'Instagram music search unavailable (' + clean(e, 90) + ')'}
    except ValueError:
        return {'none': 'Instagram music search gave an unreadable answer'}
    if not isinstance(data, dict): return {'none': 'Instagram music search gave an unexpected answer'}
    tracks = data.get('audio') if isinstance(data.get('audio'), list) else data.get('data')
    used = recent_songs(published)
    for track in tracks if isinstance(tracks, list) else []:
        if not isinstance(track, dict): continue
        audio_id = str(track.get('audio_id') or track.get('id') or '')
        if not re.fullmatch(r'\d{5,30}', audio_id) or audio_id in used: continue
        length = track.get('duration_in_ms')
        if isinstance(length, (int, float)) and length < 15000: continue
        link = str(track.get('on_platform_audio_preview_link') or '')
        if not re.fullmatch(r'https://(www\.)?instagram\.com/[\w./?=&%-]+', link): link = ''
        return {'audio_id': audio_id, 'title': clean(track.get('title'), 80) or 'Untitled',
                'artist': clean(track.get('display_artist'), 60), 'link': link}
    return {'none': 'Instagram returned no new trending song'}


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
