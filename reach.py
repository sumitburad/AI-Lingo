"""Sumit's reach and retention rules of 29 Dec for every Short (extras.py "reach").

  prompt()    what the writers are told: a hook that names the risk, short complete sentences, one idea in each picture, the
              useful part one beat before the end, and a closing checklist.
  fix()       small repairs made in code: filler words, labels nobody says, badges for names and numbers, the set's theme.
  problems()  the check before any voice or picture is made. What it finds goes back to the writer once.
  sheet()     after the voice is recorded, when each beat starts and ends, what it shows and how it leaves."""

import math
import re

BADGE = 24           # Letters on the badge under the header.
HEADER = 26          # Letters in the one header line.
SENTENCE = 18        # Words in the longest sentence; most should have 6 to 14.
LABELS = 2           # Labels on screen at once, a badge included.
WINDOWS = ((8, 12), (20, 25))   # Seconds in which something about the whole picture has to change.
LONGEST_SHOT = 5.0   # Seconds before the framing changes.

FILLER = re.compile(r'(?:(?<=\w),\s*)?\b(?:u+m+|u+h+|e+r+m*|h+m+|you know|basically|actually|literally|honestly|to be honest|sort of|kind of like|'
                    r'as you can see|in this video|in today\'s (?:video|reel|news)|let\'s (?:dive|jump) in|without further ado|well,|okay,? so|alright|'
                    r'needless to say|it is important to note that|at the end of the day)\b,?\s*', re.I)
OPENERS = re.compile(r'^(?:so|well|okay|and so),?\s+(?=\w)', re.I)
RISK = re.compile(r'\b(?:fak\w+|steal\w*|stole|leak\w*|scam\w*|wrong\w*|fail\w*|los(?:e|es|ing|t)|hack\w*|unsafe|delet\w+|install\w*|spy\w*|cop(?:y|ies|ied)|cheat\w*|ban\w*|'
                  r'crash\w*|miss\w*|invent\w*|chang\w*|guess\w*|li(?:e|es|ed|ar)|trick\w*|fool\w*|expos\w+|break\w*|broke\w*|block\w*|cost\w*|pay\w*|money|jam|dark\w*|stuck|'
                  r'forget\w*|mistak\w+|danger\w*|risk\w*|attack\w*|clon\w+|without asking|secret\w*|replac\w+|reject\w*|marks|job|password\w*|biased?|unfair\w*|'
                  r'late|slow\w*|drain\w*|die[sd]?|kill\w*|worse|never|can\'t|won\'t|doesn\'t|isn\'t)\b', re.I)
# A sentence that starts like this and has no main clause is half a sentence.
HALF = re.compile(r'^(?:only (?:if|when|because|after)|if|unless|because|although|though|while|when|whenever|until|since|which|whose|as long as|even if|than)\b', re.I)
DANGLING = re.compile(r'\b(?:the|a|an|to|of|with|and|or|but|if|for|from|your|their|its|than|that|which|because|when|as|by|in|on|at|is|are)$', re.I)
ASKED = re.compile(r'\b(?:how|what|who|where|whether)\b.*\b(?:is|are|to|of|for|from|with|by|in|on|at)$', re.I)
SMALL = set('the a an and or but of to in on at for with by from is are was were be been it its this that these those your you my our their his her they we he she '
            'i as if so than then not no do does did can could will would may might have has had just only more most very what how why when who which where one '
            'into out up over about before after all any some each every other another same new own like there here them us me too also now still because something someone than don often usually very where while below above under around always almost every though '
            'another through first themselves yourself really things thing isn doesn until already whether together'.split())
SCALE = r'(?:percent|hundred|thousand|million|billion|trillion|lakh|crore|times)'
COMMON_CAPS = {'AI', 'I', 'OK', 'TV', 'PC', 'USB', 'WiFi', 'Wi-Fi', 'US', 'UK', 'EU', 'America', 'American', 'Canada', 'Canadian', 'Singapore', 'Australia', 'Japan', 'India', 'Indian', 'Hindi', 'English', 'China', 'Chinese', 'Europe', 'European'}

# Things that belong together in one picture. Anything not listed goes with everything.
WORLDS = {
    'food': 'apple banana bread chai chilli coffee honey icecream lemon mango pizza salt samosa',
    'devices': 'battery chip cloud database gear headphones laptop phone tv wifi',
    'travel': 'auto bike bus car plane rocket',
    'sport': 'ball bat football medal trophy',
    'school': 'gradcap pencil ruler teacher',
    'health': 'hospital medicine thermometer',
    'music': 'drum guitar',
    'nature': 'bird cat dog elephant fish flower moon rain sun tree',
}
WORLD_OF = {x: w for w, xs in WORLDS.items() for x in xs.split()}
MORPHS = ('bridge',)   # The one layout that may carry a thing from one world into another.

# What may stand at the sides of the set, by the Reel's theme: words in the names of Poly Haven's free models. Nothing outside
# this list is ever used, and a theme with no model that fits gets an empty set.
SET_PIECES = {
    'security': ('padlock', 'lock', 'key', 'safe', 'telephone', 'phone', 'laptop', 'keyboard'),
    'devices': ('laptop', 'keyboard', 'monitor', 'computer', 'phone', 'telephone', 'radio', 'television', 'headphones', 'camera', 'calculator'),
    'study': ('book', 'books', 'notebook', 'binder', 'pencil', 'school', 'globe', 'ruler', 'encyclopedia', 'laptop'),
    'work': ('binder', 'notebook', 'typewriter', 'calculator', 'office', 'stapler', 'briefcase', 'laptop'),
    'science': ('chemistry', 'microscope', 'telescope', 'beaker', 'flask', 'globe', 'laptop'),
    'making': ('wrench', 'drill', 'screwdriver', 'hammer', 'pliers', 'toolbox', 'laptop'),
    'media': ('camera', 'boombox', 'cassette', 'radio', 'television', 'microphone', 'headphones'),
    'travel': ('suitcase', 'globe', 'compass', 'backpack', 'phone'),
    'health': ('stethoscope', 'medical', 'microscope', 'laptop'),
    'money': ('calculator', 'coin', 'coins', 'safe', 'register'),
}
# A piece also has to belong to this very story: its lines or headings must hold one of these words. A security camera
# has no place beside a story about phone calls, although both are about security.
IN_STORY = {
    'padlock lock': r'\b(?:un)?lock\w*|passcode|password|encrypt\w*', 'key': r'\bkeys?\b|password', 'safe': r'\bvault|\bbank|savings', 'telephone phone': r'phone|\bcall(?:s|ed|er|ing)?\b',
    'laptop keyboard computer monitor': r'laptop|computer|software|\bcod(?:e|er|ing)\b|program\w*|website|webpage|browser|terminal|chatbot|install\w*|\bapps?\b',
    'radio': r'\bradio|broadcast', 'television': r'\btv\b|television|film|movie|video', 'headphones': r'music|song|listen\w*|podcast|headphone', 'camera': r'camera|photo\w*|\bimages?\b|picture taken',
    'boombox cassette': r'music|song|\baudio', 'microphone': r'\bmic\b|microphone|record\w*|\bvoice', 'calculator': r'calculat\w*|\bsums?\b|\bmaths?\b|percent|price|\bcosts?\b|budget',
    'book books encyclopedia': r'\bbooks?\b|\bread(?:s|ing)?\b|library|dictionary', 'notebook pencil': r'\bnotes?\b|notebook|homework|assignment|handwriting|exam', 'school': r'school|student|classroom|teacher',
    'binder stapler office': r'office|document|paperwork|contract|\bfiles?\b', 'typewriter': r'\bwriter|writing|typing|essay|letter', 'briefcase': r'\bjobs?\b|office|business', 'ruler': r'measur\w*|\bruler',
    'globe': r'countr(?:y|ies)|\bworld|global|languages?|continent', 'chemistry beaker flask': r'chemi\w*|\blab\b|molecul\w*|drug', 'microscope': r'\blab\b|biolog\w*|\bcells?\b|disease|microscope',
    'telescope': r'\bspace\b|planet|\bstars?\b|telescope', 'wrench screwdriver toolbox pliers': r'repair\w*|\bfix\w*|\btools?\b|\bbuil(?:d|t|ding)\b|robot arm|factory', 'drill hammer': r'\bbuil(?:d|t|ding)\b|factory|hammer',
    'suitcase backpack': r'\btrip|luggage|flight|airport', 'compass': r'\bmaps?\b|direction|route|navigat\w*', 'stethoscope medical': r'doctor|hospital|patient|clinic|medic\w*',
    'coin coins register': r'money|\bpay\w*|price|\bcosts?\b|rupee|dollar',
}
# Sumit named these as clutter, whatever the theme.
NEVER_ON_SET = {'light', 'lights', 'lamp', 'lamps', 'lantern', 'candle', 'candles', 'candlestick', 'candelabra', 'chandelier', 'kettle', 'teapot', 'pot', 'planter', 'vase'}
THEME_WORDS = (('security', r'secur|hack|scam|password|attack|malware|privacy|fraud|clon|fake|deepfake|leak'), ('health', r'medic|health|doctor|hospital|disease|patient'),
               ('money', r'money|bank|price|pay|loan|market|invest'), ('media', r'video|music|voice|audio|image|photo|film|song'),
               ('travel', r'traffic|travel|\bmap|road|\bcar\b|flight|route'), ('science', r'scien|research|physics|biolog|lab\b|space'),
               ('work', r'\bjob|office|work|hiring|meeting|email'), ('making', r'robot|engineer|build|machine\b|factory'), ('devices', r'phone|laptop|chip|gpu|device|app\b|battery'))


STAMP = 14   # Letters on the red plate that names what goes wrong in the first picture.


# ---------- Words ----------

def plain(word):
    return re.sub(r"[^a-z0-9]", '', str(word).lower().replace('’', "'").removesuffix("'s"))


def stem(word):
    w = plain(word)
    for end in ('ing', 'ed', 'es', 's', 'ly'):
        if len(w) > len(end) + 3 and w.endswith(end): return w[:-len(end)].rstrip('e')
    return w.rstrip('e') if len(w) > 4 else w


def content(text):
    return [w for w in re.split(r'[\s/–—-]+', str(text)) if plain(w) and plain(w) not in SMALL]


def sentences(text):
    # Split only where a sentence's end is followed by a space, so "llms.txt", "Node.js" and "4.5" stay whole.
    return [s.strip() for s in re.split(r'(?:(?<=[.!?…])|(?<=[.!?…]["”’\')]))\s+', str(text).strip()) if plain(s)]


def halves(scene):
    """The scene's line as one or two parts: before and from the word where its second picture takes over."""
    words = scene['narration'].split()
    if not scene.get('visual2'): return [words]
    k = turn_at(scene)
    return [words[:k], words[k:]]


def turn_at(scene):
    """The word number where visual2 takes over: the script's "turn", else the sentence start nearest the middle."""
    words = scene['narration'].split(); n = len(words)
    want = [plain(w) for w in str(scene.get('turn') or '').split() if plain(w)]
    if want:
        for k in range(1, n - len(want) + 1):
            if [plain(w) for w in words[k:k + len(want)]] == want and .2 <= k/n <= .8: return k
    starts = [k for k in range(1, n) if re.search(r'[.,;:!?…]["”’]?$', words[k - 1]) and .25 <= k/n <= .75]
    return min(starts, key=lambda k: abs(k - n/2), default=max(1, n//2))


def claims(text):
    """The names and figures a line states, as said: "Fortune 500", "91 percent", "Claude"."""
    out, words = [], str(text).split()
    first = True; k = 0
    while k < len(words):
        w = re.sub(r"^[\"“‘'(]+|[\"”’'),.;:!?…]+$", '', words[k]); bare = re.sub(r"[’']s$", '', w)
        ends = bool(re.search(r'[.!?…]["”’]?$', words[k]))
        number = bool(re.search(r'\d', w)) or (k + 1 < len(words) and re.match(SCALE + r'\b', words[k + 1], re.I) and plain(w) not in SMALL)
        name = bool(re.match(r'[A-Z]', bare)) and bare not in COMMON_CAPS and (not first or bool(re.search(r'[A-Z0-9]', bare[1:])) or
               (not ends and k + 1 < len(words) and bool(re.match(r'[A-Z0-9]', words[k + 1]))))
        if number or name:
            run = [bare]
            while not re.search(r'[.,;:!?…]["”’]?$', words[k]) and k + 1 < len(words):
                nxt = re.sub(r"[\"”’'),.;:!?…]+$|[’']s$", '', words[k + 1])
                if not (re.match(r'[A-Z0-9]', nxt) and nxt not in COMMON_CAPS or re.fullmatch(SCALE, nxt, re.I)): break
                run.append(nxt); k += 1
            out.append(' '.join(run)); ends = bool(re.search(r'[.!?…]["”’]?$', words[k]))
        first = ends; k += 1
    return list(dict.fromkeys(out))


def on_screen(scene):
    parts = [scene.get('heading', '')]
    for key in ('visual', 'visual2'):
        if isinstance(scene.get(key), dict): parts += [str(x) for x in scene[key].get('labels') or []]
    return ' '.join(parts + [str(c.get('show', '')) for c in scene.get('callouts') or [] if isinstance(c, dict)] + [str(x) for x in scene.get('checklist') or []])


def shown_there(claim, scene):
    seen = {stem(w) for w in on_screen(scene).split()} | set(re.findall(r'\d+', on_screen(scene)))
    return all(stem(w) in seen or plain(w) in seen for w in claim.split() if plain(w) not in SMALL)


def said_in(label, words):
    """The first word of a line that says this label, or None."""
    want = {stem(w) for w in content(label)} | {plain(w) for w in re.findall(r'\d+', str(label))}
    return next((k for k, w in enumerate(words) if stem(w) in want or plain(w) in want), None) if want else None


# ---------- Before the voice: repairs in code ----------

def theme_of(script):
    if script.get('theme') in SET_PIECES: return script['theme']
    text = ' '.join([str(script.get('topic', '')), str(script.get('term', ''))] + [s['narration'] for s in script['scenes']]).lower()
    counts = {name: len(re.findall(pattern, text)) for name, pattern in THEME_WORDS}
    best = max(counts, key=counts.get)
    return best if counts[best] else 'study'


def set_pieces(script):
    """The words a model's name may hold to stand at the sides: on the theme's list and named in this story. Often none."""
    text = ' '.join(f"{s.get('narration', '')} {s.get('heading', '')}" for s in script['scenes']).lower()
    told = {w for words, pattern in IN_STORY.items() if re.search(pattern, text) for w in words.split()}
    return [w for w in SET_PIECES[theme_of(script)] if w in told]


def tidy(text):
    text = re.sub(r'\s+', ' ', FILLER.sub(' ', text)).strip()
    out = []
    for s in sentences(text):
        s = OPENERS.sub('', s)
        out.append(s[0].upper() + s[1:])
    return ' '.join(out) or text


def open_on_trouble(script):
    # The first picture shows who is affected and what goes wrong: the entity's label, a red plate on the last thing, and no
    # other small text.
    import board
    o = script.get('opening'); first = script['scenes'][0]
    if not isinstance(o, dict) or not str(o.get('entity', '')).strip(): script.pop('opening', None); return
    o = script['opening'] = {'entity': ' '.join(str(o['entity']).split()), 'failure': re.sub(r'[^A-Z0-9 %?\'’-]', '', ' '.join(str(o.get('failure') or '').split()).upper())[:STAMP + 4].strip()}
    v = board.clean(first.get('visual'))
    if not o['failure'] or not v: return
    if v['show'] not in board.OPENS:
        n = len(v['items']); v = {'show': 'lens' if n == 1 else 'versus' if n == 2 else 'steps', 'items': v['items'][:3], 'labels': v['labels'] if v['show'] not in board.OWN_LABELS else []}
    if len(v['items']) > 3 and v['show'] == 'steps': v['items'] = v['items'][:3]
    if script.get('kind') == 'lesson' and v['show'] in ('steps', 'line') and len(v['items']) > 2:
        # The learner who asks stands beside it, so the picture keeps the two things that matter.
        v = {'show': 'steps', 'items': v['items'][-2:], 'labels': v['labels'][-2:]}
    want = {stem(w) for w in content(o['entity'])}
    # An agent, a bot or an assistant is the robot in the picture, whichever thing the writer hung its name on.
    if 'robot' in v['items'] and re.search(r'\b(?:agents?|bots?|chatbots?|assistants?|robots?)\b', o['entity'], re.I):
        v['labels'] = [o['entity'] if x == 'robot' else '' for x in v['items']]
    at = next((k for k, x in enumerate(v['labels']) if want & {stem(w) for w in content(x)}), None)
    if at is None and v['show'] != 'lens':
        from things import known
        at = next((k for k, x in enumerate(v['items']) if x == known(o['entity'])), max(0, len(v['items']) - 2))
    name = o['entity'] if len(o['entity']) <= 13 else max(o['entity'].split(), key=len)
    if v['show'] == 'call': name = name[0].upper() + name[1:]  # The name on a phone's screen.
    if v['show'] == 'screen': v['labels'] = [name[:16], str(v['labels'][1])[:18] if len(v['labels']) > 1 else '']
    else: v['labels'] = [name[:16] if k == (at or 0) else '' for k in range(len(v['items']) if v['show'] != 'lens' else 1)]
    first['visual'] = v


GENERIC = re.compile(r'(?:what (?:changed|happened)|how it works|should you care|why it matters|save this(?: check)?|the (?:news|catch|rule|takeaway))\W*', re.I)
PLAIN_HEADERS = ('', 'What happened', 'How it works', 'Should you care?', 'Save this check')


def one_badge(callouts):
    # Several names read out together stand on one badge, instead of each chasing the last off the screen.
    names = [c for c in callouts if not re.search(r'\d', c['show']) and '·' not in c['show']]
    joined = ' · '.join(c['show'].upper() for c in names)
    if len(names) < 2 or len(joined) > BADGE: return callouts
    return [{'say': c['say'], 'show': joined} if c is names[0] else c for c in callouts if c is names[0] or c not in names]


def name_it(script):
    # A header that still misses the exact noun of the question gets it from the opening the fact check has already read.
    o, first = script.get('opening'), script['scenes'][0]
    if not isinstance(o, dict): return
    names = {stem(w) for w in content(o['entity'])}
    if not names or names & {stem(w) for w in content(first['heading'])} or not names & {stem(w) for w in content(first['narration'])}: return
    header = f"{o['entity']}: {o['failure'].lower()}?" if o['failure'] else o['entity']
    if len(header) <= 42: first['heading'] = header[0].upper() + header[1:]


def fix(script, last_look=False):
    """Repairs that need no writer. With last_look, what the writer still left wrong is taken off the screen."""
    script['theme'] = theme_of(script)
    open_on_trouble(script)
    for i, scene in enumerate(script['scenes']):
        if script.get('kind') != 'lesson' or i: scene['narration'] = tidy(scene['narration'])
        given = [c for c in scene.get('callouts') or [] if isinstance(c, dict) and str(c.get('say', '')).strip() and str(c.get('show', '')).strip()]
        words = scene['narration'].split()
        scene['callouts'] = [{'say': ' '.join(str(c['say']).split()), 'show': ' '.join(str(c['show']).split())[:BADGE]} for c in given
                             if said_in(c['say'], words) is not None and re.search(r'\d|[A-Z]', str(c['show']))][:3]
        for claim in claims(scene['narration']):
            # Every name and figure that is said is also seen: a badge, unless the heading or a label already has it.
            if not shown_there(claim, scene): scene['callouts'].append({'say': claim, 'show': claim[:18]})
        scene['callouts'] = one_badge(scene['callouts'])
        if not scene['callouts']: scene.pop('callouts')
        if i == 0 and (script.get('opening') or {}).get('failure'): scene.pop('callouts', None)  # The red plate has that place.
        if last_look and i == 0: name_it(script)
        if last_look and isinstance(scene.get('checklist'), list):
            said = [x for x in scene['checklist'] if said_in(x, scene['narration'].split()) is not None]
            if len(said) >= 2: scene['checklist'] = said
        if last_look and i and len(scene['heading']) > HEADER: scene['heading'] = PLAIN_HEADERS[min(i, 4) if i < len(script['scenes']) - 1 else 4]
        if last_look:
            for key, part in zip(('visual', 'visual2'), halves(scene)):
                v = scene.get(key)
                if isinstance(v, dict) and v.get('labels'):
                    v['labels'] = [x if len(str(x).split()) <= 3 and (i == 0 or said_in(x, part) is not None) else '' for x in v['labels']]
    if last_look and script.get('kind') != 'lesson':
        match(script); same_question(script)
    return script


def trim(scenes):
    """Small text that is only too long is shortened, so a good story isn't thrown away for it."""
    for i, s in enumerate(scenes):
        if i and isinstance(s.get('heading'), str) and len(s['heading']) > 42: s['heading'] = PLAIN_HEADERS[min(i, 4)]
        body = s.get('body')
        if not isinstance(body, str) or not body.strip(): body = s.get('heading') if isinstance(s.get('heading'), str) else ''
        if len(body) > 100: body = next((x for x in sentences(body) if len(x) <= 100), str(s.get('heading') or '')[:100])  # Whole sentences only: this may be shown.
        s['body'] = body


def drop_labels(script, issues):
    """True if every issue is about a label it quotes. Those labels are blanked."""
    found = []
    for issue in issues:
        if not str(issue).startswith('Label:'): return False
        quoted = {plain(x) for x in re.findall(r'["“‘\']([^"”’\']{1,40})["”’\']', str(issue))}
        hits = [(v, k) for s in script['scenes'] for v in (s.get('visual'), s.get('visual2')) if isinstance(v, dict)
                for k, x in enumerate(v.get('labels') or []) if x and plain(x) in quoted]
        if not hits: return False
        found += hits
    for v, k in found: v['labels'][k] = ''
    return bool(found)


def same_question(script):
    """The caption opens on the question the voice asks. One left over from an earlier draft is replaced."""
    hook, caption = script['scenes'][0]['narration'].strip(), str(script.get('caption') or '')
    first = re.match(r'\s*[^\n?.!]*\?', caption)
    if not first or not hook.endswith('?'): return
    asked, words = set(content(hook)), set(content(first[0]))
    if asked and len(asked & words) * 2 < len(asked): script['caption'] = hook + caption[first.end():]


# ---------- Before the voice: the check ----------

def mixed(v):
    if not isinstance(v, dict) or v.get('show') in MORPHS: return ''
    found = {WORLD_OF[x] for x in map(str, v.get('items') or []) if x in WORLD_OF}
    # A phone may stand beside a car or a school bag; food, sport, animals and music are only ever comparisons.
    return ' and '.join(sorted(found)) if len(found) > 1 and found & {'food', 'sport', 'nature', 'music'} else ''


def loose(v, part):
    """True when none of a picture's things is named, and none of its labels said, in the words spoken over it."""
    from things import known
    if not isinstance(v, dict) or not v.get('items') or v.get('show') in ('road', 'forecast', 'dial', 'dots', 'depth', 'call', 'screen', 'waves', 'locked'): return False
    # Judged kindly: "right" may be a tick, one book stands for many, and a chip, a robot and a chat bubble all stand for an AI.
    said, shown = {known(plain(w)) for w in part}, set(map(str, v['items']))
    for kin in ({'book', 'books'}, {'chip', 'robot', 'chat'}, {'person', 'teacher'}, {'laptop', 'terminal'}):
        if said & kin: said |= kin
    return not said & shown and not any(x and said_in(x, part) is not None for x in v.get('labels') or [])


def match(script):
    # A picture that has nothing to do with its words is swapped for the thing the words do name, looked at closely.
    from things import named
    for scene in script['scenes'][1:-1]:
        for key, part in zip(('visual', 'visual2'), halves(scene)):
            others = [scene.get(k) or {} for k in ('visual', 'visual2') if k != key]
            if loose(scene.get(key), part) and (told := [x for x in named(' '.join(part)) if not any(isinstance(o, dict) and x in (o.get('items') or []) for o in others)]):
                scene[key] = {'show': 'lens' if len(told) == 1 else 'versus' if len(told) == 2 else 'steps', 'items': told[:3], 'labels': [''] * min(3, len(told))}


def unfinished(text):
    """Why a line does not end as a whole sentence, or ''."""
    parts = sentences(text)
    if not parts: return 'it says nothing'
    last = parts[-1]
    body = re.sub(r'[.!?…"”’\')]+$', '', last).strip()
    if not re.search(r'[.!?]["”’\')]*$', last) or '…' in last: return f'it does not end in a full stop: "{last[-60:]}"'
    if HALF.match(body) and not (',' in body and not re.match(r'only|than|which', body, re.I)): return f'it ends on half a sentence: "{last[:80]}"'
    # "How surprised a model is." and "what to look for." are whole sentences; "is" and "for" end them properly.
    if (DANGLING.search(body) and not ASKED.search(body)) or len(body.split()) < 2: return f'it breaks off: "{last[-60:]}"'
    return ''


def problems(script):
    """(must, should): what a Reel may not go out with, and what the writer is asked to better once."""
    must, should, scenes = [], [], script['scenes']
    lesson = script.get('kind') == 'lesson'; first, last = scenes[0], scenes[-1]
    for i, scene in enumerate(scenes, 1):
        line = scene['narration']
        if m := FILLER.search(line): must.append(f'Scene {i} has the filler "{m[0].strip()}"; cut it.')
        for s in sentences(line):
            n = len(s.split())
            if n > SENTENCE + 6: must.append(f'Scene {i} has a sentence of {n} words; split it into sentences of 6 to 14 words: "{s[:70]}"')
            elif n > SENTENCE: should.append(f'Scene {i} has a sentence of {n} words; split it so that each idea lands before the picture changes: "{s[:70]}"')
        if i < len(scenes) and (why := unfinished(line)) and i > 1: should.append(f'Scene {i}: {why}. Say whole sentences.')
        if len(scene['heading']) > (HEADER if i > 1 else 42): should.append(f'Scene {i}\'s heading has {len(scene["heading"])} letters; {"the one header line holds" if i > 1 else "the opening header holds"} {HEADER if i > 1 else 42}.')
        if not lesson and i > 1 and GENERIC.fullmatch(scene['heading'].strip()): should.append(f'Scene {i}\'s heading "{scene["heading"]}" could stand over any story. Say what this scene tells, in at most {HEADER} letters.')
        if not lesson and i == 3 and isinstance(scene.get('visual'), dict) and not any(str(x).strip() for v in (scene.get('visual'), scene.get('visual2')) if isinstance(v, dict) for x in v.get('labels') or []):
            should.append('Scene 3\'s picture names none of its steps. Use steps with three things and a label for each, copied from the line in the order they are said.')
        if i == len(scenes): break
        unsaid = []
        for key, part in zip(('visual', 'visual2'), halves(scene)):
            v = scene.get(key)
            if not isinstance(v, dict): continue
            if i > 1 and not lesson and loose(v, part): should.append(f'Scene {i}\'s {key} shows {", ".join(map(str, v["items"]))}, but the words spoken over it ("{" ".join(part)[:70]}") name none of these. Show a thing those words name, or say the thing.')
            if both := mixed(v): should.append(f'Scene {i}\'s {key} mixes {both} in one picture. Keep the comparison and the real thing in separate pictures.')
            for x in v.get('labels') or []:
                if len(str(x).split()) > 3: should.append(f'Scene {i}\'s label "{x}" is longer than three words.')
                elif x and i > 1 and said_in(x, part) is None: unsaid.append(f'"{x}" ({key})')
        # One line for the scene, so that labels never crowd out what the fact check asks for.
        if unsaid: should.append(f'Scene {i} has labels that are not said while their picture is on screen: {", ".join(unsaid)}. Copy a word from that half of the line, or leave the label empty.')
    if why := unfinished(last['narration']): must.append(f'The last scene must end on a whole sentence, a rule the viewer can act on: {why}.')
    hook = first['narration']
    if not hook.strip().endswith('?'): must.append('Scene 1 must be a question.')
    if not (claims(hook) or RISK.search(hook)): should.append('Scene 1 is abstract. Name the exact risk, thing or number in the question itself.')
    if len(hook.split()) > (20 if lesson else 14): should.append(f'Scene 1 has {len(hook.split())} words; the question must land within three seconds.')
    o = script.get('opening') or {}
    if not o.get('entity'):
        (should if lesson else must).append('Scene 1 needs "opening": the exact thing affected and what visibly goes wrong with it.')
    else:
        names = {stem(w) for w in content(o['entity'])}
        for where, text in (('the question', hook), ('the first heading', first['heading'])):
            if not names & {stem(w) for w in content(text)}: must.append(f'"{o["entity"]}" must be named in {where}, in the same word.')
        if not o['failure'] and not lesson: must.append('Scene 1\'s "opening" needs "failure": what goes wrong, as the article reports it.')
        elif len(o['failure']) > STAMP or len(o['failure'].split()) > 2: should.append(f'The failure "{o["failure"]}" must be one or two words, at most {STAMP} letters.')
        elif o['failure'] and not (RISK.search(hook) or {stem(w) for w in content(o['failure'])} & {stem(w) for w in content(hook)}):
            should.append('The question must also say how it goes wrong, not only name the thing.')
    checklist = last.get('checklist')
    if not isinstance(checklist, list) or not 2 <= len([x for x in checklist if str(x).strip()]) <= 3 or any(len(str(x).split()) > 5 or len(str(x)) > 26 for x in checklist):
        should.append('The last scene needs "checklist": two or three things to do, one to five words each.')
    elif gone := [x for x in checklist if said_in(x, last['narration'].split()) is None]:
        # A row is ticked when the voice says it, so rows nobody says would tick at random.
        (must if script.get('kind') != 'lesson' and len(checklist) - len(gone) < 2 else should).append(f'The checklist has "{gone[0]}", which the last scene never says. Say each row, in its own words, in the last scene.')
    opening = {stem(w) for w in content(first['heading'])}
    cap = next((x for x in str(script.get('caption_hook') or script.get('caption', '')).splitlines() if x.strip()), '')
    if not opening & {stem(w) for w in content(hook)}: should.append('Scene 1\'s heading and its question must name the same thing.')
    if not {stem(w) for w in content(cap)} & {stem(w) for w in content(hook)}: should.append('The caption\'s first line must raise the same question as scene 1.')
    return must, should


# ---------- After the voice: when things happen ----------

def times(words, scene_words, k):
    return words[scene_words[min(k, len(scene_words) - 1)]]['start']


def turns(script, words, cuts):
    """For each scene with two pictures, when the second takes over, as a share of the scene."""
    out = {}
    for i, scene in enumerate(script['scenes']):
        mine = [k for k, w in enumerate(words) if w['scene'] == i]
        if not scene.get('visual2') or not mine: continue
        at = times(words, mine, turn_at(scene)) - .12
        out[i] = min(.8, max(.2, (at - cuts[i])/max(.1, cuts[i + 1] - cuts[i])))
    return out


def reveals(script, words, cuts, shares):
    """[{scene, start, end, text, kind}]: when each label, badge and checklist line comes on, as it is said, and goes."""
    out = []
    for i, scene in enumerate(script['scenes']):
        mine = [k for k, w in enumerate(words) if w['scene'] == i]
        if not mine: continue
        middle = cuts[i] + shares[i]*(cuts[i + 1] - cuts[i]) if i in shares else cuts[i + 1]
        split = turn_at(scene) if i in shares else len(mine)
        for key, a, b, start, end in (('visual', 0, split, cuts[i], middle), ('visual2', split, len(mine), middle, cuts[i + 1])):
            v = scene.get(key)
            if not isinstance(v, dict) or start >= end: continue
            part = [words[k]['text'] for k in mine[a:b]]
            labels = [str(x) for x in v.get('labels') or [] if str(x).strip()]
            for n, label in enumerate(labels):
                k = said_in(label, part)
                # The opening frame already shows what the question is about; elsewhere a label waits for its word.
                at = start if i == 0 else words[mine[a + k]]['start'] - .1 if k is not None else start + (end - start)*(n + .3)/len(labels)
                out.append({'scene': i, 'start': max(start, at), 'end': end, 'text': label, 'kind': 'label'})
        line = [words[k]['text'] for k in mine]
        for c in scene.get('callouts') or []:
            k = said_in(c['say'], line)
            if k is not None: out.append({'scene': i, 'start': max(cuts[i], words[mine[k]]['start'] - .1), 'end': middle if k < split else cuts[i + 1], 'text': c['show'], 'kind': 'badge'})
        for n, x in enumerate(scene.get('checklist') or []):
            k = said_in(x, line)
            at = words[mine[k]]['start'] - .1 if k is not None else cuts[i] + .3 + .5*n
            out.append({'scene': i, 'start': max(cuts[i], at), 'end': cuts[i + 1], 'text': str(x), 'kind': 'check'})
    # One badge at a time, and never more than two small texts: the newest stay, and a badge counts as one.
    for i in {r['scene'] for r in out}:
        badges = sorted((r for r in out if r['scene'] == i and r['kind'] == 'badge'), key=lambda r: r['start'])
        for a, b in zip(badges, badges[1:]): a['end'] = min(a['end'], b['start'])
        for b in badges: b['end'] = min(b['end'], b['start'] + 4)
    return sorted(out, key=lambda r: r['start'])


def visible(plan, scene, ts, kind='label'):
    """The texts of one kind on screen at a moment, within the budget."""
    now = [r for r in plan if r['scene'] == scene and r['start'] <= ts + 1e-6 < r['end']]
    if kind != 'label': return [r for r in now if r['kind'] == kind]
    room = LABELS - any(r['kind'] == 'badge' for r in now)
    return [r for r in now if r['kind'] == 'label'][-room:]


def shots(cuts, swaps, seconds):
    """[(start, end, move, new picture)]: the framing changes at every new picture, and inside any that stays longer than five seconds."""
    marks = sorted({round(t, 3) for t in [*cuts[:-1], *swaps]}) + [seconds]
    out = []
    for a, b in zip(marks, marks[1:]):
        parts = max(1, math.ceil((b - a)/LONGEST_SHOT - .02))
        for k in range(parts): out.append((a + (b - a)*k/parts, a + (b - a)*(k + 1)/parts, len(out) % 4, k == 0))
    return out


def resets(cuts, swaps):
    """Scenes whose second picture gets another shade of wall, because no new scene starts in a window where attention drops."""
    out = set()
    for a, b in WINDOWS:
        if cuts[-1] <= a or any(a - .5 <= c <= b + .5 for c in cuts[1:-1]): continue
        near = [s for s in swaps if a - 1.5 <= s <= b + 1.5]
        if near:
            s = min(near, key=lambda s: abs(s - (a + b)/2)); out.add(next(i for i in range(len(cuts) - 1) if cuts[i] <= s < cuts[i + 1]))
    return out


SHOWS = {'road': 'the vehicles bunch up', 'forecast': 'the dotted guess goes on', 'dial': 'the dial turns and the bars even out', 'dots': 'dots land on the face', 'depth': 'the dots turn into heights', 'call': 'the phone rings', 'screen': 'a bar fills by itself', 'waves': 'two voices move alike', 'locked': 'the money is stopped at the door', 'space': 'things settle by likeness', 'sort': 'things drop into two boxes', 'steps': 'one thing leads to the next', 'versus': 'two things side by side', 'funnel': 'many go in, one comes out',
         'numbers': 'a thing becomes numbers', 'bars': 'bars rise', 'loop': 'the ball goes round', 'grid': 'the odd ones are found', 'layers': 'something rises through the layers',
         'target': 'tries land closer', 'hill': 'it rolls to the lowest point', 'lens': 'the glass moves over it', 'line': 'the marker moves along', 'scale': 'the balance tips',
         'bridge': 'it is carried across', 'heap': 'the heap grows', 'blank': 'the hidden word is found', 'gate': 'one passes, one is stopped', 'spotlight': 'the light finds it'}


def sheet(script, words, cuts, shares, plan, soft):
    """The beat sheet: every picture with its start, end, line, idea, one action and exit."""
    rows = []
    for i, scene in enumerate(script['scenes']):
        mine = [w for w in words if w['scene'] == i]
        share = cuts[i] + shares[i]*(cuts[i + 1] - cuts[i]) if i in shares else None
        spans = [('visual', cuts[i], share or cuts[i + 1])] + ([('visual2', share, cuts[i + 1])] if share else [])
        for key, a, b in spans:
            v = scene.get(key)
            check = scene.get('checklist') and i == len(cuts) - 2
            rows.append({'scene': i + 1, 'start_s': round(a, 2), 'end_s': round(b, 2), 'says': ' '.join(w['text'] for w in mine if a - .13 <= w['start'] < b - .12),
                         'idea': 'checklist' if check else ' + '.join(v['items']) if isinstance(v, dict) else str(v or ''),
                         'action': 'each line is ticked as it is said' if check else SHOWS.get(v.get('show'), '') if isinstance(v, dict) else 'the drawing moves',
                         'exit': 'ends on a whole sentence' if b >= cuts[-1] - .01 else ('soft fade' if soft else 'whip to the next scene' if b == cuts[i + 1] else 'quick dissolve'),
                         'text': [f'{r["text"]} @{r["start"]:.1f}' for r in plan if r['scene'] == i and a - .01 <= r['start'] < b]})
    return rows


PUSH, HEADER_END = 1.15, 362   # How far the opening's framing and the 3D camera move in together, and where a two-line header ends.
SAFE = (36, 646, 236, 842)   # Left, right, top and bottom of the 682 by 1213 picture that apps' buttons and two lines of captions leave free.


def clashes(reel):
    """Labels that touch each other, a badge or the edge of the safe area, found by drawing every picture without a video. The
    later label of a pair is taken off the plan, so nothing overlaps on screen."""
    from motion import STAGE, BADGE_Y
    notes = []
    for _ in range(12):
        found = None
        for i in range(len(reel.timeline) - 1):
            marks = sorted({r[k] for r in reel.plan if r['scene'] == i for k in ('start', 'end')} | {reel.timeline[i], reel.timeline[i + 1]})
            for a, b in zip(marks, marks[1:]):
                if b - a < .1 or found: continue
                ts = (a + b)/2; STAGE['boxes'] = boxes = []
                reel.dry(i, ts)
                STAGE['boxes'] = None
                if i == 0:
                    # The camera moves in on the opening, so its texts are measured as they stand at the end, against the two-line header.
                    boxes[:] = [(341 + (a0 - 341)*PUSH, 606 + (b0 - 606)*PUSH, 341 + (a1 - 341)*PUSH, 606 + (b1 - 606)*PUSH, x) for a0, b0, a1, b1, x in boxes]
                if visible(reel.plan, i, ts, 'badge'): boxes.append((150, BADGE_Y - 48, 532, BADGE_Y + 48, ''))
                for n, (x0, y0, x1, y1, text) in enumerate(boxes):
                    if not text: continue
                    if x0 < SAFE[0]*(i > 0) or x1 > SAFE[1] + 36*(i == 0) or y0 < (SAFE[2] if i else HEADER_END) or y1 > SAFE[3]: found = (i, text, 'outside the safe area'); break
                    other = next((o for m, o in enumerate(boxes) if m != n and min(x1, o[2]) - max(x0, o[0]) > 6 and min(y1, o[3]) - max(y0, o[1]) > 6), None)
                    if other: found = (i, text, f'over "{other[4] or "the badge"}"'); break
        if not found: break
        i, text, why = found
        keep = [r for r in reel.plan if not (r['scene'] == i and r['text'] == text and r['kind'] == 'label')]
        notes.append(f'scene {i + 1}: "{text}" was {why}' + (', so it was taken off' if len(keep) < len(reel.plan) else ''))
        if len(keep) == len(reel.plan): break
        reel.plan = keep
    return notes


# ---------- What the writers are told ----------

def prompt(lesson):
    who = 'lesson' if lesson else 'news Reel'
    return f'''
HOLD THEM: these rules come from the account's owner and win over anything above that differs.
- First three seconds: the question itself names the exact risk, thing or number at stake, for example {'"What is AI hallucination, and why can it invent a book that never existed?"' if lesson else '"Can a coding agent install malware without asking you?"'}. No warm-up words, at most {'18' if lesson else '13'} words. Scene 1's heading and first picture show that same thing, never an abstract target, and the caption's first line raises the same question. Promise only what the {who} answers.
- The opening is a tension gap: something people take to be safe, and how it quietly goes wrong. Add "opening": {{"entity": the exact thing affected, one to three words, such as "coding agent" or "shell"; "failure": what visibly goes wrong, one or two words of at most {STAMP} letters, such as "NO PROMPT", "UNVERIFIED" or "FAKE SOURCE"}}. The question says both, and scene 1's heading uses the entity's own word, not a general one. {'The failure is what goes wrong when people misread or trust the term too far. If this term has no honest failure, leave "failure" empty rather than invent one.' if lesson else 'The failure must be one the article itself reports, in no stronger word than its own: never "malware" if it says "apps".'}
- Open on a moment the viewer knows from their own day, caught while it goes wrong, not on a diagram: a call from family ("call"), or their own computer where an AI is doing something by itself ("screen", with labels ["coding agent", "installing app"]). Use another layout only when neither fits the story. The best questions leave two readings open: "Is this your brother calling, or a cloned voice?", "Did your coding agent check that app, or just install it?"
- Scene 1's picture shows that failure from its first frame: show is one of call, screen, steps, versus, bridge, lens, line or space; its LAST item is the thing that goes wrong and gets a red ring with the failure on it. For example steps with webpage, robot, box: a page tells an agent, which installs without a prompt. Give it one label, the entity. No other scene has this mark.
- No fillers or throat-clearing anywhere: no "so", "well", "now", "actually", "basically", "let's". Sentences of 6 to 14 words, each one idea, finished before the picture changes.
- Never end a scene, and above all the last one, on half a sentence such as "Only if you let it". Write whole sentences.
- One idea a picture: a picture shows either the real thing or the everyday comparison, never both. Change from one to the other only when the picture changes. Things in one picture belong to the same world, and at least one of them is named in the words spoken over it: no heart for a surprise, no gate or ring that the line does not mention. A thing stands only for itself.
- For every scene with "visual2", add "turn": the two or three words, copied exactly from its narration, at which visual2 takes over, near the middle. Labels: at most three a picture, one to three words each, and each must use a word said while that picture is on screen, because it appears as it is said.
- Every name, number or scale that is said must be seen. Add "callouts": [{{"say": the words as said, "show": the badge, at most 16 letters, such as "FORTUNE 500" or "91%"}}] to that scene, or leave the name or number out. At most two names or numbers a scene.
- Use early what is useful: the scene before the last says what this means for the viewer and what to do about it. The last scene is the rule to keep: one short whole sentence that tells the viewer what to do, naming every item of its "checklist", two or three things to do of one to five words and at most 26 letters each, such as ["sandbox", "read the diff", "approve"]. It should also answer the opening question, so the Reel can start again without a jolt.
{'' if lesson else '''- Scene 3 explains how it happens in one picture, "steps" with three things in the order they are said: what goes in, who or what handles it, what comes out. Each has a label, and the label comes on as its word is said, for example "short clip", "voice model", "any script". The line walks through the same three. No "visual2" there. Use an everyday comparison only when these three steps would not be clear without it.
- Every heading says what this scene tells, as a small headline: "How a voice is copied", "It reached a big company". Never "What changed", "How it works" or "Should you care?".
- Two or three names said together share one callout: {"say": the first name as said, "show": "CLAUDE · CODEX · HERMES"}, at most 24 letters.
- Add "cover": the question on the cover, at most 40 letters, put to someone the viewer cares about or to the viewer: "Would your parents spot this call?"
- The last heading says who or when it is for: "Save this for your family", "Save this before you code".
'''}- One header line on screen: every heading at most {HEADER} letters, only scene 1's may have {42}.
- For viewers anywhere in the world: no currency signs, no idioms, nothing that only one country knows unless the story is about it. Money is cash or vault. Everyday comparisons use things found everywhere.
- Where the story lets the viewer protect or help someone, such as a parent, a friend or a classmate, say so in scene 4 or 5 and in the caption's second sentence. {'' if lesson else 'End the caption with one short open question about the viewer’s own experience, never one that asks for a set word, a tag or a share.'}
- Say how sure it is: "researchers found", "the company says", "in one test". Never make one test or one company's figure sound general.
- Add "theme", the one that fits best: {', '.join(SET_PIECES)}.
'''
