"""Spare Reels: finished evergreen Reels kept ready for a day when the news Reel or the lesson can't be made.

Each script is spares/<id>.json, written by hand from the pages it names. A test run with script_file=spares/<id>.json voices and
draws it and keeps the video on a release called spare-<id>. When a daily run fails, the "spare" job in reels.yml takes the
first one that has never been shown and hands it on in that Reel's place, for the same posting time. state.json then remembers
it, so a spare is shown once. A run that the owner cancels never brings out a spare."""

import json
import sys
from pathlib import Path

FOLDER = Path(__file__).with_name('spares')


def scripts():
    """The spare scripts by id, in the order they were added."""
    found = {}
    for path in sorted(FOLDER.glob('*.json')):
        try: d = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError): continue
        if d.get('spare') == path.stem: found[path.stem] = d
    return dict(sorted(found.items(), key=lambda kv: (kv[1].get('order', 99), kv[0])))


def left(state):
    """The ids of the spares no account has shown yet."""
    shown = {p.get('spare') for p in state.get('published', []) + state.get('youtube', []) + state.get('prepared', [])}
    return [k for k in scripts() if k not in shown]


def reserved(state_or_history, but=None):
    """The pictures of spares still waiting, so the daily Reels don't use them up first."""
    from lesson_art import scene_pictures
    shown = {p.get('spare') for p in state_or_history}
    return [{'visuals': scene_pictures(d)} for k, d in scripts().items() if k not in shown and k != but]


def place(script, slot):
    """Puts a spare in a daily slot: it counts as that day's news Reel or lesson."""
    return {**script, 'kind': 'lesson' if slot == 'lesson' else 'news'}


if __name__ == '__main__':
    # Prints the ids still waiting, one a line, for the workflows.
    print('\n'.join(left(json.loads(Path('state.json').read_text(encoding='utf-8')))))
