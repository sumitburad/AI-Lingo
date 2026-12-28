"""Turns the weekly key check's results into one GitHub issue for the owner (check-connections.yml). It sees only outcomes, never a key."""

import json
import os
import subprocess

LABEL = 'key-check'
WARN_DAYS = 14
KEYS = {
    'INSTAGRAM': ('Instagram', 'IG_ACCESS_TOKEN', 'Reels can\'t be posted to Instagram. Generate a new token on Meta\'s developer site and save it as the secret.'),
    'CLOUDINARY': ('Cloudinary', 'CLOUDINARY_API_KEY', 'Instagram can\'t collect the video. Check the three Cloudinary secrets against its dashboard.'),
    'YOUTUBE': ('YouTube', 'YT_REFRESH_TOKEN', 'Shorts can\'t be posted. Sign in again as the channel\'s owner and save the new refresh token.'),
    'GEMINI': ('Gemini', 'GEMINI_API_KEY', 'New Reels can\'t be written or voiced; only spare ones can go out. Make a new key in Google AI Studio.'),
    'SECOND': ('OpenRouter, the second AI', 'OPENROUTER_API_KEY', 'The daily Reels still work, but nothing takes over when Gemini\'s free limit runs out.'),
}


def findings(results, spares_left):
    """(problems, title): one line per thing that needs the owner."""
    lines, names = [], []
    for name, (label, secret, effect) in KEYS.items():
        if results.get(name) == 'failure':
            names.append(label.split(',')[0]); lines.append(f'- **{label}** failed. {effect} Secret: `{secret}`.')
    days = str(results.get('DAYS') or '')
    if days.lstrip('-').isdigit() and int(days) <= WARN_DAYS:
        names.append('Instagram token'); lines.append(f'- **Instagram token** ends in {days} days. Make a new one before then and save it as `IG_ACCESS_TOKEN`.')
    if spares_left < 2:
        names.append('spare Reels'); lines.append(f'- **Spare Reels:** {spares_left} left for days when a Reel can\'t be made.')
    return lines, 'Needs you: ' + ', '.join(names)


def gh(*args):
    return subprocess.run(['gh', *args], check=True, capture_output=True, text=True).stdout


def main():
    import spares
    with open('state.json', encoding='utf-8') as f: left = len(spares.left(json.load(f)))
    lines, title = findings(os.environ, left)
    subprocess.run(['gh', 'label', 'create', LABEL, '--color', 'D93F0B', '--description', 'A key or supply the daily Reels need', '--force'], check=True, capture_output=True)
    open_now = [str(x['number']) for x in json.loads(gh('issue', 'list', '--label', LABEL, '--state', 'open', '--json', 'number'))]
    unknown = [k for k in KEYS if os.environ.get(k) not in ('success', 'failure')]
    if unknown and not lines:
        # A check that never ran proves nothing, so an open issue stays open.
        raise SystemExit('Not checked this time: ' + ', '.join(unknown))
    if not lines:
        for n in open_now: gh('issue', 'close', n, '--comment', 'The weekly check passes again.')
        print('All keys work.'); return
    body = '\n'.join(lines) + f"\n\nDetails: {os.environ['RUN_URL']}\n\nNever paste a key into this issue; it goes only into the repository's Actions secrets.\n"
    for n in open_now: gh('issue', 'close', n, '--comment', 'A newer check is open.')
    print(gh('issue', 'create', '--title', title[:120], '--body', body, '--label', LABEL, '--assignee', os.environ['GITHUB_REPOSITORY_OWNER']).strip())


if __name__ == '__main__': main()
