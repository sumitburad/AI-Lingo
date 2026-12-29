"""A weekly watch-time report from Instagram's own stats for each posted Reel.

Instagram gives each Reel's average watch time, an estimated skip rate (how often people swiped away in the first
seconds), reach, views, saves, shares, likes, comments and reposts. The report lists the last week or two of Reels, best held
first, with each Reel's hook, so it shows which openings and words keep viewers watching. It also compares Reels made with
the reach rules (reach.py) with those before, and adds YouTube's numbers for the same Reels. Reading stats needs the token to carry
Meta's insights permission; without it the report says what to add. Read-only: nothing is posted to Instagram."""

import re
import statistics

METRICS = ('ig_reels_avg_watch_time', 'reels_skip_rate', 'reach', 'views', 'saved', 'shares', 'likes', 'comments', 'reposts')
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


def report(graph, token, published, today, days=14, youtube=None):
    """(title, markdown body). `youtube` is what youtube.stats() found, by the video's fingerprint, and a note."""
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
    def per_thousand(stats, name):
        n, reach = stats.get(name), stats.get('reach')
        return 1000*n/reach if isinstance(n, (int, float)) and isinstance(reach, (int, float)) and reach else None
    def hold(stats):
        skip = stats['reels_skip_rate']
        return 100 - skip if isinstance(skip, (int, float)) else None
    def plays(stats):
        return stats['views']/stats['reach'] if isinstance(stats.get('views'), (int, float)) and stats.get('reach') else None
    tube, tube_note = youtube or ({}, '')
    def share_watched(p, stats):
        # How much of the Reel people saw on average. An older record has no length, so YouTube's copy gives it.
        length = p.get('seconds') or tube.get(p.get('video_sha256'), {}).get('seconds')
        secs = seconds(stats)
        return min(100, 100*secs/length) if secs and isinstance(length, (int, float)) and length else None
    def show(value, form): return form.format(value) if value is not None else ''
    # How much of the Reel is watched compares short and long ones fairly; seconds alone favour the long ones.
    rows.sort(key=lambda r: (-(share_watched(r[0], r[1]) or 0), -(seconds(r[1]) or 0)))
    lines = [f'The {len(rows)} Reels posted since {since}, best held first, from Instagram\'s own stats.', '',
             '| Date | Reel | Hook | Past 3 s | Watched | Avg watch | Plays per person | Reach | Sends per 1,000 | Saves per 1,000 | Likes, comments, reposts |',
             '|---|---|---|---|---|---|---|---|---|---|---|']
    for p, stats, hook in rows:
        lines.append('| ' + ' | '.join([
            p.get('date', '') + (' *' if p.get('rules') else ''), cell(('Lesson: ' if p.get('kind') == 'lesson' else 'News: ') + str(p.get('term') or p.get('topic') or ''), 40),
            cell(hook), show(hold(stats), '{:.0f}%'), show(share_watched(p, stats), '{:.0f}%'), show(seconds(stats), '{:.1f} s'), show(plays(stats), '{:.2f}'),
            show(stats['reach'], '{}'), show(per_thousand(stats, 'shares'), '{:.1f}'), show(per_thousand(stats, 'saved'), '{:.1f}'),
            ', '.join('?' if stats[k] is None else str(stats[k]) for k in ('likes', 'comments', 'reposts'))]) + ' |')
    measures = (('Past 3 s', lambda p, s: hold(s), '{:.0f}%'), ('Watched', share_watched, '{:.0f}%'), ('Plays per person', lambda p, s: plays(s), '{:.2f}'),
                ('Sends per 1,000', lambda p, s: per_thousand(s, 'shares'), '{:.1f}'), ('Saves per 1,000', lambda p, s: per_thousand(s, 'saved'), '{:.1f}'),
                ('Reach', lambda p, s: s['reach'], '{:.0f}'))
    new, old = [r for r in rows if r[0].get('rules')], [r for r in rows if not r[0].get('rules')]
    if new and old:
        # The middle Reel of each group, so one that took off or flopped doesn't decide the comparison.
        lines += ['', '**With the new reach rules (marked *) and before them, the middle Reel of each group**', '', '| Measure | New rules | Before |', '|---|---|---|']
        for name, value, form in measures:
            got = [[x for x in (value(p, s) for p, s, _ in group) if x is not None] for group in (new, old)]
            lines.append(f'| {name} | ' + ' | '.join(f'{form.format(statistics.median(g))} ({len(g)})' if g else '' for g in got) + ' |')
        if min(len(new), len(old)) < 6: lines += ['', 'With fewer than six Reels on one side, a difference can be chance.']
    held = [r for r in rows if hold(r[1]) is not None or seconds(r[1]) is not None]
    if len(held) >= 4:
        lines += ['', '**Held viewers longest:** ' + '; '.join(f'"{cell(h, 60)}"' for _, _, h in held[:2]),
                  '', '**Lost viewers fastest:** ' + '; '.join(f'"{cell(h, 60)}"' for _, _, h in held[-2:])]
    shown = [(p, tube[p['video_sha256']], h) for p, _, h in rows if p.get('video_sha256') in tube]
    if shown:
        extra = any('watched' in t for _, t, _ in shown)
        lines += ['', '**The same Reels on YouTube Shorts**', '', '| Date | Hook | Views | Likes | Comments |' + (' Watched | Shares | Stayed to watch |' if extra else ''),
                  '|---|---|---|---|---|' + ('---|---|---|' if extra else '')]
        for p, t, h in shown:
            lines.append('| ' + ' | '.join([p.get('date', ''), cell(h), *(show(t.get(k), '{}') for k in ('views', 'likes', 'comments')),
                                            *((show(t.get('watched'), '{:.0f}%'), show(t.get('shares'), '{:.0f}'), show(t.get('stayed'), '{:.0f}%')) if extra else ())]) + ' |')
    if tube_note: lines += ['', tube_note]
    lines += ['', '**Past 3 s** is the share of views that weren\'t skipped in the first three seconds. **Watched** is the average watch time as a share of the Reel\'s length. '
              '**Plays per person** above 1 means people played it again, which is the nearest thing to a loop count: Instagram gives neither loops nor the '
              'second-by-second retention curve to apps, so for those open the Reel\'s own insights in the Instagram app. **Sends** are Instagram\'s shares.',
              '', 'Instagram marks the skip rate and views as estimates that are still being developed, so read small differences with care.']
    return title, '\n'.join(lines)


PERMISSION_HELP = '''Instagram didn't share the stats, because the access token can't read insights yet.

To switch them on, in the Meta app that posts the Reels:
1. Open **Instagram API → API setup with Unified login** and edit the publishing configuration.
2. Use its edit option to add the optional permission **instagram_manage_insights** next to the ones already there. (pages_read_engagement is not offered there and is not needed.)
3. Under **Generate access tokens**, press **Generate token** beside @aintechsimplified and accept the new permissions.
4. In GitHub, replace the secret **IG_ACCESS_TOKEN** with the new token.
5. Run **Weekly watch-time report** from the Actions tab to check it works.

Posting keeps working with the old token until then.'''
