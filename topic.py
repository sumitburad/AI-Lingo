"""The owner's own topic for the next news Reel.

The owner opens an issue titled "Topic: ..." (or uses the "Morning news topic" form, which adds the news-topic label)
with a link to the news, by 8 AM. The next news Reel is made about it, from that page, and the issue is then closed
with a link to the Reel. Only issues opened by the repository owner count, because anyone can open an issue in a
public repository. With no such issue, the news is picked from the feeds as before.
"""

import datetime as dt
import json
import os
import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit

LABEL = 'news-topic'
MAX_AGE = dt.timedelta(days=3)
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
SKIP = {'script', 'style', 'noscript', 'svg', 'nav', 'header', 'footer', 'aside', 'form', 'button', 'figure'}


def plain(s):
    return ' '.join(unescape(re.sub(r'<[^>]*>', ' ', str(s))).split())


def github(request, method, path, **kwargs):
    token = os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    if not token: raise RuntimeError('No GitHub token for topic issues')
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28'}
    return request(method, 'https://api.github.com/' + path, headers=headers, timeout=20, **kwargs)


def sections(body):
    # An issue form's answers, under its "### Question" headings.
    out, key = {}, None
    for line in (body or '').splitlines():
        m = re.match(r'#{2,4}\s+(.+?)\s*$', line)
        if m:
            key = m[1].lower(); out[key] = []
        elif key:
            out[key].append(line)
    return {k: '\n'.join(v).strip() for k, v in out.items() if '\n'.join(v).strip() not in ('', '_No response_')}


def parse(issue):
    body = issue.get('body') or ''
    form = sections(body)
    title = re.sub(r'^\s*topic\s*[:\-–]\s*', '', issue.get('title', ''), flags=re.I).strip()
    topic = next((v for k, v in form.items() if k.startswith('topic')), '') or title
    links = []
    for url in re.findall(r'https://[^\s<>()\[\]"\']+', issue.get('title', '') + '\n' + body):
        url = url.rstrip('.,;:!?')
        host = urlsplit(url).hostname or ''
        if host and url not in links and not host.endswith('github.com'): links.append(url)
    notes = next((v for k, v in form.items() if k.startswith('note')), '')
    if not form:
        notes = re.sub(r'https://\S+', ' ', body)
    notes = ' '.join(notes.split())
    return {'issue': issue['number'], 'url': issue.get('html_url', ''), 'topic': ' '.join(topic.split())[:120],
            'links': links[:3], 'notes': notes[:1500]}


def find(request, now=None):
    """The owner's oldest open topic issue from the last three days, or None."""
    repo, owner = os.getenv('GITHUB_REPOSITORY', ''), os.getenv('GITHUB_REPOSITORY_OWNER', '')
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo): return None
    owner = owner or repo.split('/')[0]
    now = now or dt.datetime.now(dt.timezone.utc)
    issues = github(request, 'GET', f'repos/{repo}/issues',
                    params={'state': 'open', 'sort': 'created', 'direction': 'asc', 'per_page': 50}).json()
    for issue in issues:
        if 'pull_request' in issue or (issue.get('user') or {}).get('login', '').lower() != owner.lower(): continue
        labels = {(l.get('name') or '').lower() for l in issue.get('labels', [])}
        if LABEL not in labels and not re.match(r'\s*topic\s*[:\-–]', issue.get('title', ''), re.I): continue
        created = dt.datetime.fromisoformat(issue['created_at'].replace('Z', '+00:00'))
        if now - created > MAX_AGE: continue
        return parse(issue)
    return None


class Page(HTMLParser):
    """The title, description, date and article text of a news page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.paragraphs, self.stack, self.ld, self.title = {}, [], [], [], ''
        self.current, self.in_ld, self.in_title = None, False, False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or '') for k, v in attrs}
        if tag == 'meta':
            key = (a.get('property') or a.get('name') or a.get('itemprop') or '').lower()
            if key and a.get('content') and key not in self.meta: self.meta[key] = a['content']
            return
        if tag == 'script' and 'ld+json' in a.get('type', ''): self.in_ld = True; self.ld.append('')
        if tag == 'title': self.in_title = True
        if tag in ('br', 'img', 'hr', 'link', 'input', 'source', 'wbr'): return
        self.stack.append(tag)
        if tag in ('p', 'li', 'h2') and not SKIP & set(self.stack): self.current = []

    def handle_endtag(self, tag):
        if tag == 'script': self.in_ld = False
        if tag == 'title': self.in_title = False
        if tag in ('p', 'li', 'h2') and self.current is not None:
            text = ' '.join(''.join(self.current).split())
            if len(text) >= 50: self.paragraphs.append(text)
            self.current = None
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag: pass

    def handle_data(self, data):
        if self.in_ld: self.ld[-1] += data
        elif self.in_title: self.title += data
        elif self.current is not None: self.current.append(data)

    def article(self):
        found = {}
        def walk(x):
            if isinstance(x, dict):
                for k in ('articleBody', 'headline', 'datePublished', 'description'):
                    if isinstance(x.get(k), str) and k not in found: found[k] = x[k]
                for v in x.values(): walk(v)
            elif isinstance(x, list):
                for v in x: walk(v)
        for block in self.ld:
            try: walk(json.loads(block))
            except ValueError: pass
        return found


def read_page(url, request):
    r = request('GET', url, timeout=20, headers={'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml',
                                                 'Accept-Language': 'en'})
    if 'html' not in r.headers.get('content-type', 'text/html') or len(r.content) > 6_000_000:
        raise RuntimeError('Not a news page')
    page = Page(); page.feed(r.text[:3_000_000])
    ld, m = page.article(), page.meta
    title = plain(m.get('og:title') or ld.get('headline') or m.get('twitter:title') or page.title)
    description = plain(m.get('og:description') or m.get('description') or ld.get('description') or '')
    body = plain(ld.get('articleBody') or ' '.join(page.paragraphs))
    date = m.get('article:published_time') or ld.get('datePublished') or ''
    site = plain(m.get('og:site_name') or '') or urlsplit(url).hostname.removeprefix('www.')
    text = body if description and description[:60] in body else (description + ' ' + body).strip()
    return {'title': title[:240], 'text': text[:3000], 'date': date[:25], 'site': site[:60]}


def sources(topic, request):
    """The topic's links as news items, as the feeds give them. Returns (items, reason when none could be used)."""
    items, problems = [], []
    for url in topic['links']:
        page = None
        try:
            page = read_page(url, request)
        except Exception as e:
            problems.append(f'{urlsplit(url).hostname}: {str(e)[:80] if isinstance(e, RuntimeError) else type(e).__name__}')
        text = page['text'] if page and len(page['text']) >= 200 else ''
        if not text and len(topic['notes']) >= 80:
            # The page couldn't be read, so the owner's notes stand in for it.
            text = topic['notes']
        if not text:
            problems.append(f'{urlsplit(url).hostname}: no article text')
            continue
        date = (page or {}).get('date') or dt.datetime.now(dt.timezone.utc).isoformat()
        items.append({'id': len(items) + 1, 'source': (page or {}).get('site') or urlsplit(url).hostname,
                      'url': url, 'title': (page or {}).get('title') or topic['topic'], 'summary': text,
                      'date': date})
    if not topic['links']:
        problems.append('the issue has no https link to the news')
    return items, '; '.join(problems)


def close(request, record, reel_url):
    """Tell the owner on the topic issue what happened to it, and close it."""
    repo = os.getenv('GITHUB_REPOSITORY', '')
    if not record or not re.fullmatch(r'[\w.-]+/[\w.-]+', repo): return
    n = int(record['issue'])
    if record.get('used'):
        body = f"Today's news Reel is about this topic. Video, caption and posting time: {reel_url}"
    else:
        reason = re.sub(r'[^\w\s.,:;!?\'()/-]', '', str(record.get('reason', '')))[:300]
        body = (f"This topic couldn't be used ({reason}), so today's Reel picked a story from the news feeds: {reel_url}\n\n"
                'Open a new topic issue to try again, with a link to a news page that can be read without signing in, '
                'or a few lines of notes.')
    github(request, 'POST', f'repos/{repo}/issues/{n}/comments', json={'body': body})
    github(request, 'PATCH', f'repos/{repo}/issues/{n}', json={'state': 'closed', 'state_reason': 'completed'})
