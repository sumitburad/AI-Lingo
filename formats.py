"""The shapes a news Reel can take, so one script order doesn't repeat day after day (extras.py "formats").

Every shape has five scenes and opens on a question. offer() gives the writer the three shapes that have rested longest,
never one of the last two used; the writer picks the one that suits the story, and state.json remembers it. In every shape the
useful part comes in scene 4 and scene 5 is the rule to keep (Sumit's 29 Dec rules)."""

import json

USUAL = 'explain'   # What every news Reel was before formats: Reels without a recorded format count as this one.
REST = 2            # News Reels a format rests before it may come back.

FORMATS = {
    'explain': {
        'name': 'How it works',
        'suits': 'a new ability, a study or a chip whose working is the interesting part',
        'scenes': ['the hook: a question that names what is at stake in something the viewer meets every day',
                   'the news: who did what, attributed, with the one detail from the source that matters most',
                   'the term: what it means and how it works, step by step: what goes in, who or what handles it, what comes out; an everyday comparison only where the steps need one',
                   'so what: the reason or trade-off behind it, and what the viewer can do with it now',
                   'the rule: one thing to do or check, which answers the hook'],
        'headings': 'such as "The idea: a map" or "Where you will meet it"',
        'pictures': 'Scene 3 shows the comparison and scene 4 the real thing again.'},
    'catch': {
        'name': 'Sounds like, and the catch',
        'suits': 'a launch, a claim or a price that sounds better, worse or simpler than the source shows',
        'scenes': ['the hook: ask whether the thing people will assume from the headline is really true, starting "Can", "Does", "Is" or "Will", with the exact thing named',
                   'what it sounds like and what the source says: the news, attributed, then the exact detail that changes the picture. Say "it is easy to think", '
                   'never that a person or company said it unless the source quotes them',
                   'how it works: the term, step by step, so that it is plain why the easy conclusion fails; an everyday comparison only where the steps need one',
                   'the catch: the limit, condition or cost stated in the source, and what the viewer should do because of it',
                   'the rule: one thing to check next time, which answers the hook'],
        'headings': 'such as "Sounds like: free" or "The catch: Android only"',
        'pictures': 'Scene 2 changes from the easy conclusion to the condition, and scene 4 shows the limit, for example with gate, lens or scale.'},
    'change': {
        'name': 'Before and after',
        'suits': 'something people already do that now works differently',
        'scenes': ['the hook: a question about the exact job the viewer does by hand, or gets wrong, today',
                   'before and now: how it was done, then who changed what, attributed, and for whom it is available',
                   'how it works: the term behind the change, step by step: what goes in, who or what handles it, what comes out; an everyday comparison only where the steps need one',
                   'what to do with it: when to use it, and what still needs a person, from the source',
                   'the rule: one thing to keep doing yourself, which answers the hook'],
        'headings': 'such as "Before: by hand" or "Now: one tap"',
        'pictures': 'Scene 2 changes from the old way to the same things rearranged in the new way, so the two can be compared.',
        'extra': 'Time, money or effort saved may be mentioned only when the source gives the figure.'},
    'beats': {
        'name': 'What changed, who it affects, should you care',
        'suits': 'a rule, a security problem, an outage or a policy with clear consequences for some people',
        'scenes': ['the hook: a question that names the danger or the change and the thing it reaches',
                   'what changed and who it affects: who found or did what, attributed, then the exact people, places, versions or accounts the source names',
                   'how it works: the term behind it, step by step: what goes in, who or what handles it, what comes out; an everyday comparison only where the steps need one',
                   'should you care: an honest answer in the words of the source\'s own limits, which may be "not yet", with the defence or the next step. '
                   'No reassurance or warning the source does not support',
                   'the rule: the defence as two or three things to do, which answers the hook'],
        'headings': 'such as "Three agencies warn" or "It reached a big company", never a general one such as "What changed" or "Should you care?"',
        'pictures': 'Scene 2 changes from what happened to who it reached, and scene 4 shows the defence at work, for example with gate or steps.'},
    'number': {
        'name': 'One number, explained',
        'suits': 'a story whose source gives one striking figure with its unit, date and owner',
        'scenes': ['the hook: a question that starts from the figure or from what it puts at stake',
                   'the number: the figure exactly as the source states it, with whose figure it is and what it counts',
                   'how big that is and what it measures: the term behind it, through one everyday comparison that needs no new figure',
                   'what it leaves out: what the figure does not tell, from the source or from how such figures work, and how to read it',
                   'the rule: what to ask when a number like this turns up, which answers the hook'],
        'headings': 'such as "The number: 91%" or "What it leaves out"',
        'pictures': 'Scene 2 shows the figure as a label or a callout, for example with bars or spotlight.'},
}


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
            'and the facts in its article, follow its order, and return its key as "format". The headings carry the shape, so let each '
            'name its step where it can. Every line must make sense to someone who only listens, and picks up from the one before. Bring in the '
            'term through what it does in this story, never with "This uses" or "This is called".\n')
    for key in names:
        f = FORMATS[key]
        text += f'- "{key}" ({f["name"]}). Suits {f["suits"]}. ' + ' '.join(f'{n}: {s}.' for n, s in enumerate(f['scenes'], 1))
        text += f' Headings {f["headings"]}. {f["pictures"]}' + (f' {f["extra"]}' if f.get('extra') else '') + '\n'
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
