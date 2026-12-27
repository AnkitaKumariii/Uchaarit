"""Pairs of words that differ in one sound, from pronunciation_list.py.

When someone says "leave" for "live", Saaras writes "leave", so the words alone look fine. Then only the sentence can tell that
they meant the other word. These are the words to ask about. Very common ones, such as "it" and "eat" or "so" and "show", are
left out, because they would be asked about in nearly every answer.
"""

_PAIRS = """
sip ship, sell shell, sock shock, sore shore, sign shine, same shame, save shave, sake shake, suit shoot, seat sheet,
mass mash, class clash, sort short, self shelf, sin shin, crass crash
pan fan, copy coffee, copies coffees, past fast, pill fill, pour four, pool fool, pine fine, pound found, pair fair, pit fit,
pace face, pale fail, palm farm, leap leaf, cup cuff, wipe wife, lap laugh, peel feel, peeling feeling, pig fig, fry pry,
prize fries, pull full, pear fear, pact fact, pail fail, clip cliff, chip chief, supper suffer,
ship sheep, live leave, living leaving, fill feel, filling feeling, sit seat, bit beat, hit heat, slip sleep,
slipping sleeping, chip cheap, rich reach, pick peak, still steel, hill heel, list least, mill meal, fit feet,
lid lead, dip deep, sick seek, grin green, bin bean, kin keen
zest jest, zealous jealous, raise rage, buzz budge
"""

# Nobody means the first one, so it is only asked about when Saaras wrote it.
_NEVER_MEANT = "sirt shirt, sop shop, cheaps chips, sleeped slipped, pinned find, pone phone, pipty fifty"


def _pairs(text: str) -> list[list[str]]:
    return [pair.split() for pair in text.replace("\n", ",").split(",") if pair.strip()]


def _read() -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = {}
    both_ways = [way for one, other in _pairs(_PAIRS) for way in ((one, other), (other, one))]
    for said, meant in both_ways + _pairs(_NEVER_MEANT):
        found[said] = (*found.get(said, ()), meant)
    return found


SOUND_ALIKES = _read()
