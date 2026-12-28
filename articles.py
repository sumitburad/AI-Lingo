"""Full articles for the news Reels, so facts come from the story itself and not from a feed's summary (extras.py "articles").

open_all()   opens the newest stories' pages on their publishers' own sites, a few per publisher, and takes their text. A page that
             robots.txt closes, that is for subscribers, that asks for a sign-in or that shows too little text is left alone;
             its feed text is used instead, as before.
grounded()   holds a script to its article: each fact needs a quote that is on the page word for word, and its numbers
             must be in that quote.

The article's text is only used while the script is written and checked. It is never saved: state.json and the preview keep the
feed's summary, the link and short quotes. (Reader and quote check first written for the Intel Invest channel.)"""

import datetime as dt
import json
import re
import time
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests

AGENT = 'AILingoNewsReader'
HEADERS = {'User-Agent': AGENT + '/1.0', 'Accept-Language': 'en'}
WALL = re.compile(r'captcha|verify (?:that )?you are (?:a )?human|are you a robot|access denied|enable javascript and cookies', re.I)
DOMAINS = {'Google AI': 'blog.google', 'Hugging Face': 'huggingface.co', 'GitHub Blog': 'github.blog', 'TechCrunch AI': 'techcrunch.com',
           'Ars Technica': 'arstechnica.com', 'The Verge': 'theverge.com'}
AI_WORDS = re.compile(r'\b(AI|A\.I\.|artificial intelligence|machine learning|models?|chatbots?|LLMs?|neural|GPUs?|chips?|agents?|robots?|'
                      r'OpenAI|ChatGPT|Anthropic|Claude|Gemini|DeepMind|Copilot|Llama|Mistral|Nvidia|deepfakes?|data cent(?:er|re)s?|algorithms?)\b')
MAX_BYTES, LEAST, KEPT = 4_000_000, 700, 9000
OPENED, PER_PUBLISHER, SECONDS = 14, 4, 170
WRITER_CHARS = 4500   # Of each article in the writer's prompt; the checker reads all that is kept.


class Closed(RuntimeError):
    """The page can't be used; the message says why in a few words."""


def clean(text):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', str(text or ''))).split())


# ---------- Opening pages politely ----------

_robots, _last = {}, {}


def on_site(url, domain):
    parts = urlsplit(url); host = (parts.hostname or '').lower()
    return parts.scheme == 'https' and (host == domain or host.endswith('.' + domain))


def get(url, domain, accept):
    """GET a page on the publisher's own site, at most one a second per site."""
    for _ in range(5):
        if not on_site(url, domain): raise Closed("left the publisher's site")
        host = urlsplit(url).hostname
        time.sleep(max(0, _last.get(host, 0) + 1 - time.time()))
        try:
            with requests.get(url, headers={**HEADERS, 'Accept': accept}, timeout=(8, 15), stream=True, allow_redirects=False) as r:
                _last[host] = time.time()
                if r.is_redirect:
                    url = urljoin(url, r.headers.get('Location', '')); continue
                if r.status_code != 200: raise Closed(f'HTTP {r.status_code}')
                body = b''
                for chunk in r.iter_content(65536):
                    body += chunk
                    if len(body) > MAX_BYTES: raise Closed('page too large')
                charset = (re.search(r'charset=["\']?([\w-]+)', r.headers.get('Content-Type', '')) or [None, 'utf-8'])[1]
                try: return body.decode(charset, 'replace')
                except LookupError: return body.decode('utf-8', 'replace')
        except requests.RequestException as e:
            raise Closed(type(e).__name__) from None
    raise Closed('too many redirects')


def allowed(url, domain):
    host = urlsplit(url).hostname
    if host not in _robots:
        rules = RobotFileParser()
        try:
            rules.parse(get(f'https://{host}/robots.txt', domain, 'text/plain,*/*').splitlines())
        except Closed as e:
            # No robots.txt means open. A site that errors or doesn't answer is left alone.
            rules.parse(['User-agent: *', 'Allow: /' if str(e) in ('HTTP 400', 'HTTP 404', 'HTTP 410') else 'Disallow: /'])
        _robots[host] = rules
    return _robots[host].can_fetch(AGENT, url)


class Page(HTMLParser):
    SKIP = {'script', 'style', 'nav', 'footer', 'aside', 'form', 'button', 'noscript', 'figcaption', 'header', 'svg'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.p, self.paras, self.ld, self.in_ld = 0, None, [], [], False

    def handle_starttag(self, tag, attrs):
        if tag == 'script' and 'ld+json' in (dict(attrs).get('type') or ''): self.in_ld = True; self.ld.append('')
        if tag in self.SKIP: self.skip += 1
        if tag in ('p', 'h2', 'li') and not self.skip: self.p = ''

    def handle_endtag(self, tag):
        if tag == 'script': self.in_ld = False
        if tag in self.SKIP and self.skip: self.skip -= 1
        if tag in ('p', 'h2', 'li') and self.p is not None:
            text = ' '.join(self.p.split())
            if len(text) > (80 if tag == 'li' else 40): self.paras.append(text)
            self.p = None

    def handle_data(self, data):
        if self.in_ld: self.ld[-1] += data
        elif self.p is not None and not self.skip: self.p += data


def nodes(blocks):
    for block in blocks:
        try: queue = [json.loads(block, strict=False)]
        except ValueError: continue
        while queue:
            x = queue.pop()
            if isinstance(x, list): queue += x
            elif isinstance(x, dict):
                yield x
                queue += [v for v in x.values() if isinstance(v, (list, dict))]


def article_text(html):
    page = Page(); page.feed(html); page.close()
    body = ''
    for node in nodes(page.ld):
        if str(node.get('isAccessibleForFree', '')).lower() == 'false': raise Closed('for subscribers')
        if isinstance(node.get('articleBody'), str) and len(clean(node['articleBody'])) > len(body): body = clean(node['articleBody'])
    paras = ' '.join(dict.fromkeys(page.paras))
    text = body if len(body) > .6 * len(paras) and len(body) >= LEAST else paras
    if len(text) < LEAST: raise Closed('asks for a sign-in or a check' if WALL.search(html[:20000]) else f'too little text ({len(text)} characters)')
    return text


def read(url, domain):
    if not allowed(url, domain): raise Closed('robots.txt closes this page')
    return article_text(get(url, domain, 'text/html'))


def line_up(items):
    """Which stories to open: AI stories first, newest first, taking turns between publishers so none crowds out the rest."""
    piles = {}
    for x in sorted(items, key=lambda x: (not AI_WORDS.search(x['title'] + ' ' + x['summary'][:600]), [-ord(c) for c in x['date'][:19]])):
        piles.setdefault(x['source'], []).append(x)
    piles = {k: v[:PER_PUBLISHER] for k, v in piles.items()}
    return [pile[n] for n in range(PER_PUBLISHER) for pile in piles.values() if n < len(pile)][:OPENED]


def open_all(items, log=print):
    """The stories for the writer, each with "text". Stories whose article was read come first and leave thin feed items out."""
    begun, full, rest, why = time.time(), [], [], {}
    for x in line_up(items):
        try:
            if time.time() - begun > SECONDS: raise Closed('out of time')
            full.append({**x, 'text': read(x['url'], DOMAINS[x['source']])[:KEPT], 'full': True})
        except Closed as e:
            why.setdefault(f'{x["source"]}: {e}', []).append(x)
            rest.append({**x, 'text': x['summary'], 'full': False})
    log(f'Articles read in full: {len(full)} of {len(full) + len(rest)}' + (' (' + ', '.join(f'{k}: {sum(x["source"] == k for x in full)}' for k in dict.fromkeys(x['source'] for x in full)) + ')' if full else ''))
    for reason, xs in why.items(): log(f'  Feed text used, {reason}' + (f' ({len(xs)} stories)' if len(xs) > 1 else ''))
    if len(full) < 4: full += [x for x in rest if len(x['text']) >= 400 or len(full) < 2]
    out = full or [{**x, 'text': x['summary'], 'full': False} for x in items]
    for n, x in enumerate(out, 1): x['id'] = n
    return out


def for_writer(items):
    return [{'id': x['id'], 'source': x['source'], 'title': x['title'], 'date': x['date'], 'full': x.get('full', False),
             'text': x.get('text', x.get('summary', ''))[:WRITER_CHARS]} for x in items]


def for_checker(items):
    return [{'id': x['id'], 'source': x['source'], 'title': x['title'], 'date': x['date'], 'text': x.get('text', x.get('summary', ''))} for x in items]


def stored(items):
    """What is kept of the sources once the Reel is made: never the article's text."""
    return [{k: (v[:600] if k == 'summary' else v) for k, v in x.items() if k not in ('text', 'full', 'owner')} for x in items]


PROMPT = ('THE ARTICLES. Each entry in SOURCE DATA has "text": the article itself when "full" is true, otherwise only the feed\'s text. Wherever '
          'these instructions speak of the summaries, they mean this text. Prefer a story whose article you have in full, and use what only '
          'the article has: the exact figure, the condition, the reason given, what was tested, what does not work yet. First list in "facts" the '
          'four to seven facts the Reel rests on, each with "source" (its ID), "claim" (one plain sentence) and "quote" (8 to 30 consecutive '
          'words copied exactly from that text, no dots or edits, holding every number in the claim). Then write the Reel from these facts '
          'alone. If the article states no limit, condition or open question about the news, choose another story. The hook, the scene that says why it matters and the takeaway are where drafts usually '
          'overstate: they may not name a danger, a benefit or a group of people that the article does not.\n')


# ---------- Quotes and numbers ----------

SMALL = {w: str(i) for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen '
                                         'fifteen sixteen seventeen eighteen nineteen'.split())}
SMALL.update({w: str(i * 10) for i, w in enumerate('_ _ twenty thirty forty fifty sixty seventy eighty ninety'.split()) if i > 1})


def flat(text):
    return re.sub(r'[^a-z0-9.%$₹€£]+', ' ', str(text).lower().replace(',', '').replace('’', "'")).strip()


def figures(text):
    """The numbers a text states, in one spelling: '1,554' and '1554', 'three' and '3'."""
    low = re.sub(r'(?<=\d),(?=\d)', '', str(text).lower())
    out = {n.rstrip('0').rstrip('.') if '.' in n else str(int(n)) for n in re.findall(r'(?<![\d.])\d+(?:\.\d+)?', low)}
    # "one" is too common as an ordinary word to count here.
    return out | {SMALL[w] for w in re.findall(r'[a-z]+', low) if w in SMALL and w not in ('one', 'zero')}


def quoted(quote, text):
    q = flat(quote).strip(' .')
    return len(q) >= 20 and q in flat(text)


def check_facts(facts, sources):
    """(kept, problems): a fact stays only if its quote is in the source it names and its numbers are in that quote."""
    by_id, kept, problems = {x['id']: x for x in sources}, [], []
    for f in facts if isinstance(facts, list) else []:
        if not isinstance(f, dict): continue
        claim, quote, src = clean(f.get('claim'))[:300], clean(f.get('quote'))[:400], by_id.get(f.get('source'))
        if not src or not claim: problems.append(f'A fact names no source of this Reel: {claim[:90]}'); continue
        if not quoted(quote, src.get('text', src.get('summary', ''))): problems.append(f'This quote is not in the article word for word: {quote[:110]}'); continue
        extra = figures(claim) - figures(quote) - figures(src['date'][:10].replace('-', ' '))
        if extra: problems.append(f'{", ".join(sorted(extra))} is not in the quote given for: {claim[:90]}'); continue
        kept.append({'source': src['id'], 'claim': claim, 'quote': quote})
    return kept, problems


def grounded(script, sources):
    """(problems that need a rewrite, notes for the checker). Keeps only the proven facts in the script."""
    kept, problems = check_facts(script.get('facts'), sources)
    script['facts'] = kept
    if len(kept) < 3:
        return ([f'Only {len(kept)} facts are proven by an exact quote from the article; at least three are needed.'] + problems)[:5], ''
    said = ' '.join([script['caption']] + [f'{s["heading"]} {s["body"]} {s["narration"]}' for s in script['scenes']])
    known = figures(' '.join(f'{x["title"]} {x.get("text", x.get("summary", ""))} {x["date"][:10].replace("-", " ")}' for x in sources))
    loose = sorted(figures(said) - known)
    notes = ''
    if problems: notes += 'These claims could not be proven by a quote; reject the draft if it still uses them: ' + json.dumps(problems[:5], ensure_ascii=False) + '. '
    if loose: notes += ('These numbers are in the draft but not in the articles: ' + ', '.join(loose[:12]) + '. Reject the draft unless each one plainly belongs to the '
                        'everyday comparison or counts something shown on screen. ')
    return [], notes
