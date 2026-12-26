"""The sentences for practising pronunciation. The words between stars are the ones each set is about.

Each set is about two sounds that people swap, because that is what Azure can tell. In our tests with computer voices it caught
32 of 34 swaps of these sounds, and called no right word wrong. It could not tell V from W, a missing or extra sound (iskool),
silent letters that are said, or stress, so there are no sets for those. Try new sounds with real sound first.

Use plain words only, with no numbers, hyphens or short forms, so that Azure's words can be matched with ours.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SoundSet:
    name: str
    tip: str
    sounds: dict[str, str]  # The two, as Azure writes them and as the page does.
    sentences: tuple[str, ...]


SETS = {
    "s-sh": SoundSet(
        "S and SH",
        "For S, smile a little and keep your tongue close to your teeth. For SH, make your lips round and pull your tongue back.",
        {"s": "S", "ʃ": "SH"},
        (
            "*She* *sent* the *shirt* back to the *shop*.",
            "The *ship* brings *sugar* and *salt*.",
            "*Sit* in the *shade* and eat your *snack*.",
            "I am *sure* the *station* is *safe*.",
            "He *showed* us the *same* *shoes*.",
        ),
    ),
    "z-j": SoundSet(
        "Z and J",
        "Z is a long, buzzing S, and your tongue never blocks the air. For J, your tongue touches the top of your mouth first.",
        {"z": "Z", "dʒ": "J"},
        (
            "The *zoo* is *busy* in *January*.",
            "*Just* add a *zero* at the end.",
            "These *jeans* have a broken *zip*.",
            "I *use* a *jug* for the *juice*.",
            "The *judge* gave us a *prize*.",
        ),
    ),
    "f-p": SoundSet(
        "F and P",
        "For F, your top teeth rest on your lower lip and the air keeps moving. For P, close both lips, then let go.",
        {"f": "F", "p": "P"},
        (
            "*Please* *fill* in the *form*.",
            "My *father* *paid* the *full* *fee*.",
            "The *photo* is on my *phone*.",
            "*Put* the *coffee* near the *fan*.",
            "*Fifty* *people* came on *Friday*.",
        ),
    ),
    "i-ee": SoundSet(
        "Short I and long EE",
        "Hold the long one, as in sheep and leave. Keep the short one quick, as in ship and live.",
        {"ɪ": "a short I", "i": "a long EE"},
        (
            "The *ship* was carrying *sheep*.",
            "They *live* here but *leave* on Monday.",
            "*Fill* the glass and *feel* how cold it is.",
            "Please *sit* in this *seat*.",
            "*Eat* a *bit* of the *cheese*.",
        ),
    ),
}
