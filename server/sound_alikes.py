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
chair share, chairs shares, watching washing, chin shin, ditch dish, witch wish
vet bet, vote boat, van ban, vent bent, curve curb, vase base
glass grass, lane rain, lock rock, load road, lace race, collect correct, fly fry, cloud crowd, alive arrive
bed bad, pen pan, bet bat, mat met, gas guess, flash flesh, lag leg, bag beg, pack peck
cut cat, cup cap, hut hat, bug bag, luck lack, mud mad, truck track, bunk bank, uncle ankle, fun fan
"""

# Only asked about when Saaras wrote the first one, because nobody means it, or because the second one is so common.
_ONE_WAY = """
sirt shirt, sop shop, cheaps chips, sleeped slipped, pinned find, pone phone, pipty fifty,
berry very, bury very, vest best, chop shop, light right, sand send, buck back, wash watch, mush much, rush much,
cash catch, lead read, pray play, prays plays, grow glow
"""


def _pairs(text: str) -> list[list[str]]:
    return [pair.split() for pair in text.replace("\n", ",").split(",") if pair.strip()]


def _read() -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = {}
    both_ways = [way for one, other in _pairs(_PAIRS) for way in ((one, other), (other, one))]
    for said, meant in both_ways + _pairs(_ONE_WAY):
        found[said] = (*found.get(said, ()), meant)
    return found


SOUND_ALIKES = _read()
