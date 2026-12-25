"""What the coach says when someone may be thinking about ending their life.

The words are fixed on purpose. This is no place for a model to improvise.
"""

import re

_SIGNS = re.compile(
    r"suicid|kill(ing)? myself|end(ing)? my life|(hurt|harm|cut)(ting|ing)? myself"
    r"|(no|any) (point|reason|use) (in |of |to )?(living|live|life)"
    r"|(want|wish|going) to die|better off dead|(don't|do not|dont) (want to (live|be alive)|feel like living)"
    r"|mar ?(jaana|jana|na) (chahta|chahti)|jeena nahi[n]? (chahta|chahti)",
    re.IGNORECASE,
)

# Tele MANAS is the Indian government's free mental health line, open day and night.
MESSAGE = (
    "I'm really sorry you feel this way, and I'm glad you said it. Let's leave the practice for now. "
    "Please talk to someone you trust today, or call Tele MANAS on 1 4 4 1 6. It is free, day and night."
)


def needs_care(text: str) -> bool:
    return bool(_SIGNS.search(text.replace("’", "'")))
