"""The sentences for practising pronunciation. The words between stars are the ones each set is about.

Every set is about sounds that can turn a word into another word, or letters and beats that people miss. "Th" is left out
on purpose, because people mostly understand it in any accent. Use plain words only, with no numbers, hyphens or short
forms, so that Azure's words can be matched with ours.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SoundSet:
    name: str
    tip: str
    sentences: tuple[str, ...]


SETS = {
    "v-w": SoundSet(
        "V and W",
        "For V, your top teeth touch your lower lip. For W, make your lips round, and your teeth touch nothing.",
        (
            "We *visited* the *village* last *winter*.",
            "Wear a warm *vest* in this *weather*.",
            "The *video* is *very* *well* made.",
            "I *want* to *vote* this *week*.",
            "The *van* was *waiting* near the *wall*.",
        ),
    ),
    "s-sh": SoundSet(
        "S and SH",
        "For S, smile a little and keep your tongue close to your teeth. For SH, make your lips round and pull your tongue back.",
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
        (
            "*Please* *fill* in the *form*.",
            "My *father* *paid* the *full* *fee*.",
            "The *photo* is on my *phone*.",
            "*Put* the *coffee* near the *fan*.",
            "*Fifty* *people* came on *Friday*.",
        ),
    ),
    "long-short": SoundSet(
        "Long and short vowels",
        "Hold the long ones, as in sheep and pool. Keep the short ones quick, as in ship and full.",
        (
            "The *ship* was carrying *sheep*.",
            "They *live* here but *leave* on Monday.",
            "*Fill* the glass and *feel* how cold it is.",
            "The *pool* is *full* today.",
            "*Look* at the *moon* from the *roof*.",
        ),
    ),
    "together": SoundSet(
        "Sounds that sit together",
        "Say each sound with no extra vowel. School starts with S, and asked is only one beat.",
        (
            "I *asked* for *help* *twice*.",
            "My *school* *starts* in *spring*.",
            "She *helped* me with the *first* *step*.",
            "He *worked* in *sports* for six *months*.",
            "They *fixed* the *street* *lights*.",
        ),
    ),
    "silent": SoundSet(
        "Letters you don't say",
        "Leave out the T in listen and castle, the B in doubt, the P in receipt and cupboard, the S in island, and the first D in Wednesday.",
        (
            "*Listen* to it again on *Wednesday*.",
            "I *doubt* that the *receipt* is right.",
            "The *island* has an old *castle*.",
            "The plates are in the *cupboard*.",
            "I *often* *listen* to music on the bus.",
        ),
    ),
    "interview": SoundSet(
        "Long words for interviews",
        "Every long word has one strong part, as in reSPONsible and deVELoped. Say that part longer and louder.",
        (
            "I am *responsible* and I enjoy a *challenge*.",
            "My *colleagues* are *comfortable* asking me for help.",
            "I *developed* a new *schedule* for the team.",
            "I want to improve my *communication*.",
            "My *experience* is in *customer* *management*.",
        ),
    ),
}
