"""Post an AI Lingo Reel to YouTube as a Short.

The same reviewed 1080x1920 video and caption that go to Instagram are uploaded through the YouTube Data API.
A vertical video up to three minutes long is shown as a Short. Nothing here runs unless the owner sets the
repository variables ENABLE_PUBLISH and ENABLE_YOUTUBE to true.
"""
import json
import os
import re

TOKEN_URL = 'https://oauth2.googleapis.com/token'
UPLOAD_URL = 'https://www.googleapis.com/upload/youtube/v3/videos'
CHANNEL_URL = 'https://www.googleapis.com/youtube/v3/channels?part=id&mine=true'
PRIVACY = ('private', 'unlisted', 'public')
TITLE_LIMIT = 100        # YouTube's title limit, in characters
DESCRIPTION_LIMIT = 5000  # YouTube's description limit, in bytes
TAGS_LIMIT = 500          # YouTube's limit for all tags together, in characters


def no_angle_brackets(text):
    # YouTube rejects titles and descriptions that contain < or >.
    return text.replace('<', '').replace('>', '')


def title_of(d):
    """The caption's first line: the hook, which names the news or the word. Hashtags are left out."""
    first = next((line for line in d['caption'].splitlines() if line.strip()), d['topic'])
    first = ' '.join(re.sub(r'#\w+', '', no_angle_brackets(first)).split()) or d['topic']
    if len(first) <= TITLE_LIMIT:
        return first
    cut = first[:TITLE_LIMIT - 1].rsplit(' ', 1)[0].rstrip(' ,;:-')
    return cut + '…'


def description_of(d):
    text = no_angle_brackets(d['caption']).strip()
    if len(text.encode('utf-8')) > DESCRIPTION_LIMIT:
        raise RuntimeError('Caption too long for a YouTube description')
    return text


def tags_of(d):
    tags, total = [], 0
    for tag in re.findall(r'#([A-Za-z][A-Za-z0-9]*)', d['caption']):
        if tag.lower() in (t.lower() for t in tags):
            continue
        if total + len(tag) + 1 > TAGS_LIMIT:
            break
        tags.append(tag)
        total += len(tag) + 1
    return tags


def privacy():
    value = os.getenv('YT_PRIVACY', 'private')
    if value not in PRIVACY:
        raise RuntimeError('YT_PRIVACY must be private, unlisted or public')
    return value


def metadata(d):
    return {
        'snippet': {'title': title_of(d), 'description': description_of(d), 'tags': tags_of(d),
                    'categoryId': '27',  # Education
                    'defaultLanguage': 'en', 'defaultAudioLanguage': 'en'},
        # The narration is a realistic AI voice, so the video is marked as containing synthetic media.
        'status': {'privacyStatus': privacy(), 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True},
    }


def access_token(request, require):
    return request('POST', TOKEN_URL, data={
        'client_id': require('YT_CLIENT_ID'), 'client_secret': require('YT_CLIENT_SECRET'),
        'refresh_token': require('YT_REFRESH_TOKEN'), 'grant_type': 'refresh_token'}).json()['access_token']


def upload(d, video, request, require, token=None):
    """Upload the video and return its YouTube ID. This is the step that cannot be taken back."""
    token = token or access_token(request, require)
    meta = metadata(d)
    size = video.stat().st_size
    start = request('POST', UPLOAD_URL + '?uploadType=resumable&part=snippet,status',
                    headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json; charset=UTF-8',
                             'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)},
                    data=json.dumps(meta))
    location = start.headers.get('Location', '')
    if not location.startswith(UPLOAD_URL):
        raise RuntimeError('YouTube did not return an upload address')
    with video.open('rb') as f:
        result = request('PUT', location, headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'video/mp4'},
                         data=f, timeout=600).json()
    video_id = result.get('id')
    if not isinstance(video_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{6,20}', video_id):
        raise RuntimeError('YouTube did not return a video ID')
    # YouTube can lock an upload as private (for example an unverified project); say so plainly in the log.
    actual = (result.get('status') or {}).get('privacyStatus')
    wanted = meta['status']['privacyStatus']
    if isinstance(actual, str) and actual != wanted:
        print(f'::warning::YouTube set the video to {actual[:20]}, not {wanted}. Check it in YouTube Studio.')
    return video_id


# ---------- Numbers for the weekly report. Read-only. ----------

def length_of(text):
    m = re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', str(text or ''))
    return sum(int(x or 0)*k for x, k in zip(m.groups(), (3600, 60, 1))) if m else None


def stats(posted, request, require, today, since):
    """({video fingerprint: numbers}, note). Views, likes and comments come with the permission posting already has. How much was
    watched, shares and who stayed need YouTube's analytics permission; without it the note says so."""
    import urllib.parse
    mine = [p for p in posted if p.get('youtube_id') and p.get('video_sha256') and p.get('date', '') >= since][-50:]
    if not mine: return {}, ''
    token = access_token(request, require); head = {'Authorization': f'Bearer {token}'}; out = {}
    data = request('GET', 'https://www.googleapis.com/youtube/v3/videos?part=statistics,contentDetails&id=' + ','.join(p['youtube_id'] for p in mine), headers=head).json()
    by_id = {x.get('id'): x for x in data.get('items', [])}
    for p in mine:
        if x := by_id.get(p['youtube_id']):
            n = x.get('statistics', {})
            out[p['video_sha256']] = {'seconds': length_of(x.get('contentDetails', {}).get('duration')),
                                      **{k: int(n[v]) for k, v in (('views', 'viewCount'), ('likes', 'likeCount'), ('comments', 'commentCount')) if str(n.get(v, '')).isdigit()}}
    query = urllib.parse.urlencode({'ids': 'channel==MINE', 'startDate': since, 'endDate': today, 'dimensions': 'video',
                                    'metrics': 'averageViewPercentage,shares,views,engagedViews', 'filters': 'video==' + ','.join(p['youtube_id'] for p in mine), 'maxResults': 50})
    try:
        rows = request('GET', 'https://youtubeanalytics.googleapis.com/v2/reports?' + query, headers=head).json().get('rows') or []
    except RuntimeError as e:
        print('YouTube analytics not available:', re.sub(r'\s+', ' ', str(e))[:90])
        return out, ('YouTube also counts how much of a Short is watched, its shares and how many stayed instead of swiping. Those need one more permission on the '
                     'YouTube key (yt-analytics.readonly), which the key made for posting does not have.')
    names = {p['youtube_id']: p['video_sha256'] for p in mine}
    for vid, watched, shares, views, stayed, *_ in rows:
        if names.get(vid) in out: out[names[vid]].update(watched=watched, shares=shares, **({'stayed': 100*stayed/views} if views else {}))
    return out, ''
