"""Optional Reel changes tried after studying two well-performing reference Reels (22 Dec 2026).

Each one is off unless REEL_EXTRAS names it, so the daily Reels stay as they are until the owner picks:
  headline  a big hook headline over the first two seconds, its key word highlighted
  pictures  scenes 2 to 4 change picture halfway, so something new shows every two or three seconds
  learner   a small clay learner asks the opening question in their own voice, and the robot answers
  comment   the caption ends with the lesson's number in the series and one question to answer in the comments
REEL_EXTRAS=all turns on all four. REEL_VOICE_LANGUAGE=hinglish reads the narration in Hinglish (Roman script),
with the on-screen headings and cards still in English."""

import os

NAMES = ('headline', 'pictures', 'learner', 'comment')


def chosen():
    raw = os.getenv('REEL_EXTRAS', '').strip().lower()
    if raw in ('all', 'on', 'yes'): return set(NAMES)
    return {x.strip() for x in raw.replace(' ', ',').split(',') if x.strip() in NAMES}


def on(name):
    return name in chosen()


def hinglish():
    return os.getenv('REEL_VOICE_LANGUAGE', 'english').strip().lower() == 'hinglish'
