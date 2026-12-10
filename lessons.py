"""The evening lessons' words: the numbered terms in the "Ai Lingo" file, each with a meaning and an analogy."""

import re
from pathlib import Path

WORD_LIST = Path(__file__).with_name('Ai Lingo')


def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def word_list():
    # In the file's order. A term listed twice is taught once, from its first entry.
    entries, entry, section = [], None, ''
    for line in WORD_LIST.read_text(encoding='utf-8').splitlines():
        line = ' '.join(line.split())
        if m := re.fullmatch(r'\d+\.\d+\.? (.+)', line):
            entry = {'section': section, 'term': m[1]}
            entries.append(entry)
        elif m := re.fullmatch(r'\d+\. (.+)', line):
            section, entry = m[1], None
        elif entry and (m := re.fullmatch(r'(?:\S )?(Meaning|Analogy): (.+)', line)):
            entry[m[1].lower()] = m[2]
    words = {}
    for entry in entries:
        if 'meaning' in entry and 'analogy' in entry: words.setdefault(norm(entry['term']), entry)
    return list(words.values())


def words_due(history):
    # Words no Reel has explained yet, in list order, then the rest from the longest ago. So when the whole list has
    # been taught, it starts again from the top.
    last = {}
    for reel in history:
        key = norm(reel.get('term', ''))
        last[key] = max(last.get(key, ''), reel.get('date', ''))
    return sorted(word_list(), key=lambda word: last.get(norm(word['term']), ''))
