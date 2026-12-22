"""A weekly watch-time report from Instagram's own stats for each posted Reel.

Instagram gives each Reel's average watch time, an estimated skip rate (how often people swiped away in the first
seconds), reach, views, saves and shares. The report lists the last week or two of Reels, best held first, with each
Reel's hook, so it shows which openings and words keep viewers watching. Reading stats needs the token to carry
Meta's insights permission; without it the report says what to add. Read-only: nothing is posted to Instagram."""

import re

METRICS = ('ig_reels_avg_watch_time', 'reels_skip_rate', 'reach', 'views', 'saved', 'shares')
NEEDS_PERMISSION = ('10', '200', '190')  # Meta's codes for a missing permission or a token without it.


def metric(graph, token, media_id, name):
    """One metric's value, None if Instagram has none for this Reel; raises PermissionError without the permission."""
    try:
        data = graph('GET', f'{media_id}/insights', token, {'metric': name})
    except RuntimeError as e:
        code = re.search(r'code (\w+)', str(e))
        if code and code.group(1) in NEEDS_PERMISSION: raise PermissionError(str(e)) from None
        return None
    for row in data.get('data', []) if isinstance(data, dict) else []:
        values = row.get('values') or []
        if values and isinstance(values[0].get('value'), (int, float)): return values[0]['value']
        if isinstance(row.get('total_value'), dict) and isinstance(row['total_value'].get('value'), (int, float)):
            return row['total_value']['value']
    return None


def hook_of(graph, token, media_id, record):
    if record.get('hook'): return record['hook']
    try:
        caption = graph('GET', media_id, token, {'fields': 'caption'}).get('caption') or ''
    except RuntimeError:
        caption = ''
    first = next((line.strip() for line in caption.splitlines() if line.strip()), '')
    return first or record.get('term') or record.get('topic') or ''


def cell(text, limit=70):
    text = ' '.join(str(text).split()).replace('|', '/')
    return text if len(text) <= limit else text[:limit - 1] + '…'


def report(graph, token, published, today, days=14):
    """(title, markdown body)."""
    import datetime as dt
    since = (dt.date.fromisoformat(today) - dt.timedelta(days=days)).isoformat()
    reels = [p for p in published if p.get('media_id') and p.get('date', '') >= since]
    title = f'Watch-time report, week to {today}'
    if not reels:
        return title, 'No Reels were posted in the last two weeks, so there is nothing to report yet.'
    rows = []
    try:
        for p in reels:
            stats = {name: metric(graph, token, p['media_id'], name) for name in METRICS}
            rows.append((p, stats, hook_of(graph, token, p['media_id'], p)))
    except PermissionError as e:
        code = re.search(r'code (\w+)', str(e))
        code = code.group(1) if code else '?'
        reason = ('the token itself was refused (Meta code 190): it may be pasted incompletely, expired, or made for '
                  'another account' if code == '190' else f'Meta refused the stats request (code {code}), which means '
                  'the token does not carry the insights permission')
        print('Instagram refused the stats: Meta code', code)
        return title, f'Why: {reason}.\n\n' + PERMISSION_HELP
    def seconds(stats):
        ms = stats['ig_reels_avg_watch_time']
        return ms/1000 if isinstance(ms, (int, float)) else None
    rows.sort(key=lambda r: -(seconds(r[1]) or 0))
    lines = [f'Instagram\'s own stats for the {len(rows)} Reels posted since {since}, best held first. '
             'Average watch time is how long people watched on average; skip rate is Instagram\'s estimate of how '
             'often people swiped away in the first seconds.', '',
             '| Date | Reel | Hook | Avg watch | Watched | Skip rate | Reach | Saves | Shares |',
             '|---|---|---|---|---|---|---|---|---|']
    for p, stats, hook in rows:
        secs = seconds(stats)
        length = p.get('seconds')
        watched = f'{min(100, round(100*secs/length))}%' if secs and isinstance(length, (int, float)) and length else ''
        skip = stats['reels_skip_rate']
        lines.append('| ' + ' | '.join([
            p.get('date', ''), cell(('Lesson: ' if p.get('kind') == 'lesson' else 'News: ') + str(p.get('term') or p.get('topic') or ''), 40),
            cell(hook), f'{secs:.1f} s' if secs is not None else '', watched,
            f'{skip:.0f}%' if isinstance(skip, (int, float)) else '',
            *(str(stats[k]) if stats[k] is not None else '' for k in ('reach', 'saved', 'shares'))]) + ' |')
    held = [r for r in rows if seconds(r[1]) is not None]
    if len(held) >= 4:
        lines += ['', '**Held viewers longest:** ' + '; '.join(f'"{cell(h, 60)}"' for _, _, h in held[:2]),
                  '', '**Lost viewers fastest:** ' + '; '.join(f'"{cell(h, 60)}"' for _, _, h in held[-2:])]
    lines += ['', 'Instagram marks the skip rate and views as estimates that are still being developed, so read '
              'small differences with care.']
    return title, '\n'.join(lines)


PERMISSION_HELP = '''Instagram didn't share the stats, because the access token can't read insights yet.

To switch them on, in the Meta app that posts the Reels:
1. Open **Instagram API → API setup with Unified login** and edit the publishing configuration.
2. Use its edit option to add the optional permission **instagram_manage_insights** next to the ones already there. (pages_read_engagement is not offered there and is not needed.)
3. Under **Generate access tokens**, press **Generate token** beside @aintechsimplified and accept the new permissions.
4. In GitHub, replace the secret **IG_ACCESS_TOKEN** with the new token.
5. Run **Weekly watch-time report** from the Actions tab to check it works.

Posting keeps working with the old token until then.'''
