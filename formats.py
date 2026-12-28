"""The shapes a news Reel can take, so one script order doesn't repeat day after day (extras.py "formats").

Every shape has five scenes and opens on a question. offer() gives the writer the three shapes that have rested longest,
never one of the last two used; the writer picks the one that suits the story, and state.json remembers it. The small
label above each heading shows the shape on screen."""

import json

USUAL = 'explain'   # What every news Reel was before formats: Reels without a recorded format count as this one.
REST = 2            # News Reels a format rests before it may come back.

FORMATS = {
    'explain': {
        'name': 'How it works',
        'suits': 'a new ability, a study or a chip whose working is the interesting part',
        'scenes': ['the hook: a question about something the viewer meets every day',
                   'the news: who did what, attributed, with the one or two details from the source that matter most',
                   'the term: what it means and how it works, through one everyday comparison',
                   'look closer: the reason behind the news, or the trade-off',
                   'the takeaway: one line worth remembering that answers the hook'],
        'pictures': 'Scene 3 shows the comparison and scene 4 shows the inside of the thing.',
        'labels': ['', 'THE NEWS', 'THE IDEA', 'LOOK CLOSER', 'REMEMBER THIS']},
    'catch': {
        'name': 'Sounds like, and the catch',
        'suits': 'a launch, a claim or a price that sounds better, worse or simpler than the source shows',
        'scenes': ['the hook: ask whether the thing people will assume from the headline is really true, starting "Can", "Does", "Is" or "Will"',
                   'what it sounds like: the news, attributed, and the easy conclusion a viewer would jump to. Say "it is easy to think", '
                   'never that a person or company said it unless the source quotes them',
                   'what the source says: the exact detail that changes the picture',
                   'how it works: the term, through one everyday comparison that explains why the easy conclusion fails',
                   'the catch: the limit, condition or cost stated in the source, as one line worth remembering that answers the hook'],
        'pictures': 'Scene 2 shows the easy conclusion and scene 3 or 5 shows the condition, for example with gate, lens, scale or hill.',
        'labels': ['', 'SOUNDS LIKE', 'THE SOURCE SAYS', 'HOW IT WORKS', 'THE CATCH']},
    'change': {
        'name': 'Before and after',
        'suits': 'something people already do that now works differently',
        'scenes': ['the hook: a question about how the viewer does this today',
                   'before: how it was done, or what was not possible, as the source or any textbook has it. No complaint about old tools',
                   'now: the news, attributed: who changed what, and for whom it is available',
                   'how it works: the term behind the change, through one everyday comparison',
                   'still true: what has not changed or still needs a person, from the source, as one line worth remembering that answers the hook'],
        'pictures': 'Scene 2 shows the old way and scene 3 the same things rearranged in the new way, so the two can be compared.',
        'extra': 'Time, money or effort saved may be mentioned only when the source gives the figure.',
        'labels': ['', 'BEFORE', 'NOW', 'HOW IT WORKS', 'STILL TRUE']},
    'beats': {
        'name': 'What changed, who it affects, should you care',
        'suits': 'a rule, a security problem, an outage or a policy with clear consequences for some people',
        'scenes': ['the hook: a question about whether this reaches the viewer',
                   'what changed: who did what, attributed, in one plain sentence and one detail',
                   'how it works: the term behind it, through one everyday comparison',
                   'who it affects: the exact people, places, versions or accounts the source names. Say who is not affected only if the source does',
                   'should you care: an honest answer, in the words of the source\'s own limits, which may be "not yet" or "only if". No reassurance or warning the source does not support'],
        'pictures': 'Scene 4 sorts who is affected from who is not, for example with sort, gate or grid.',
        'labels': ['', 'WHAT CHANGED', 'HOW IT WORKS', 'WHO IT AFFECTS', 'SHOULD YOU CARE?']},
    'number': {
        'name': 'One number, explained',
        'suits': 'a story whose source gives one striking figure with its unit, date and owner',
        'scenes': ['the hook: a question that this figure answers, without giving the figure away',
                   'the number: the figure exactly as the source states it, with whose figure it is and what it counts',
                   'how big that is: an everyday sense of its size that needs no new figure and no arithmetic',
                   'what it measures: the term behind it and how it is counted or how it works',
                   'what it leaves out: what the figure does not tell, from the source or from how such figures work, as one line worth remembering'],
        'pictures': 'Scene 2 shows the figure itself as a label, for example with numbers, bars or spotlight.',
        'labels': ['', 'THE NUMBER', 'HOW BIG IS THAT?', 'WHAT IT MEASURES', 'WHAT IT LEAVES OUT']},
}


# The labels of a spare Reel (spares.py), which is an evergreen explainer and never one of the daily shapes.
SPARE = ['', 'THE IDEA', 'HOW IT WORKS', 'LOOK CLOSER', 'REMEMBER THIS']


def used(history):
    """The formats of past news Reels, oldest first."""
    return [p.get('format') if p.get('format') in FORMATS else USUAL for p in history if p.get('kind', 'news') == 'news' and p.get('date') and not p.get('spare')]


def offer(history, most=3):
    """The formats the next news Reel may use, longest rested first."""
    past = used(history)
    last = {name: max((n for n, f in enumerate(past) if f == name), default=-1) for name in FORMATS}
    free = [name for name in FORMATS if name not in past[-REST:]]
    # Never used comes first, in the order above.
    return sorted(free, key=lambda name: last[name])[:most]


def plan(names, lengths):
    """The part of the news prompt that sets the order of the scenes."""
    text = ('THE SHAPE. Use exactly five scenes in one of these shapes. Choose the shape whose description suits the story you picked '
            'and the facts in its article, follow its order, and return its key as "format". The names in capitals are shown on screen '
            'by the app, so do not write them in headings or say them, but every line must still make sense to someone who only listens: answer in whole '
            'sentences, never with a loose "Only if". Each line picks up from the one before. Bring in the term through what it does in this story, never '
            'with "This uses" or "This is called".\n')
    for key in names:
        f = FORMATS[key]
        text += f'- "{key}" ({f["name"]}). Suits {f["suits"]}. ' + ' '.join(f'{n}: {s}.' for n, s in enumerate(f['scenes'], 1))
        text += f' {f["pictures"]}' + (f' {f["extra"]}' if f.get('extra') else '') + '\n'
    return text + lengths + ' '


def settle(script, names):
    """Keeps the format the writer named when it was one of those offered; otherwise the first one offered."""
    if script.get('format') not in names: script['format'] = names[0]
    return script['format']


def rules(script):
    """What the checker is told about the shape."""
    f = FORMATS.get(script.get('format'))
    if not f: return ''
    return (f'It was asked to follow this order: {json.dumps(f["scenes"])}. The order is a guide to its style, so never reject a draft because a '
            'scene or the hook follows it loosely or words it differently. Do reject it if it puts an assumption, a claim or a saving into the '
            'mouth of the sources that they do not state. ')


def labels(script):
    n = len(script.get('scenes', []))
    if script.get('spare') and n == len(SPARE): return list(SPARE)
    f = FORMATS.get(script.get('format'))
    return list(f['labels']) if f and n == len(f['labels']) and script.get('kind') != 'lesson' else [''] * n
