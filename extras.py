"""Optional Reel changes tried after studying two well-performing reference Reels (22 Dec 2026).

Each one is off unless REEL_EXTRAS names it, so the daily Reels stay as they are until the owner picks:
  headline  a big hook headline over the first two seconds, its key word highlighted
  pictures  scenes 2 to 4 change picture halfway, so something new shows every two or three seconds
  learner   a small clay learner asks the opening question in their own voice, and the robot answers
  comment   the caption ends with the lesson's number in the series and one question to answer in the comments
  teach     Sumit's 23 Dec notes: lessons open on "What is <word>?", run about 30 to 40 seconds at a calmer pace,
            fade softly between pictures instead of cutting with a flash, and end on a save or comment prompt
  deep      Sumit's 26 Dec notes, for lessons and news: a senior teacher's voice, more depth on fewer points (lessons get
            a sixth scene that looks closer), facts from notes.json, and pictures built on the teacher's board that
            don't repeat from Reel to Reel (board.py)
  formats   Sumit's 28 Dec yes to the blueprint, news only: the Reel takes one of five shapes (formats.py), and never the
            shape of the last two news Reels
  articles  the same yes, news only: facts come from the full article, each held to an exact quote from it (articles.py)
  reach     Sumit's 29 Dec rules for reach and retention, for every Reel (reach.py): the risk in the first line, short whole
            sentences, pictures and labels that come on as they are said, one header, one lit word a caption, a set dressed for
            the theme, a new framing every few seconds, a closing checklist, and a check before anything is recorded
REEL_EXTRAS=all turns on all of them; formats and articles change nothing in a lesson. REEL_VOICE_LANGUAGE=hinglish reads the narration in Hinglish (Roman script),
with the on-screen headings and cards still in English."""

import os

NAMES = ('headline', 'pictures', 'learner', 'comment', 'teach', 'deep', 'formats', 'articles', 'reach')


def chosen():
    raw = os.getenv('REEL_EXTRAS', '').strip().lower()
    if raw in ('all', 'on', 'yes'): return set(NAMES)
    return {x.strip() for x in raw.replace(' ', ',').split(',') if x.strip() in NAMES}


def on(name):
    return name in chosen()


def teaching(d=None):
    # The teach extra applies to lessons only.
    return on('teach') and (d is None or d.get('kind') == 'lesson')


def scenes(d=None):
    # How many scenes a script has: a deep lesson takes one more, to look closer at how the thing works.
    return 6 if on('deep') and (d or {}).get('kind') == 'lesson' else 5


def hinglish():
    return os.getenv('REEL_VOICE_LANGUAGE', 'english').strip().lower() == 'hinglish'
