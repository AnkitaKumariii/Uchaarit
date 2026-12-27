"""What people can practise saying: pairs of sounds that they swap, and sentences from everyday life.

A pair is only here if Azure could tell its two sounds apart in our tests with real sound, and hardly ever called a right word
wrong. On 27 December 2026 we tried 18 more pairs with computer voices, and these five passed: 28 of 30 swaps were heard, and
none of the pairs was found in 1,400 words that were said right. The others missed too many swaps or called right words wrong,
such as T for TH, S for Z, T for D and a short U for OO. Earlier, Azure could not tell V from W, a missing or extra sound
(iskool), silent letters that are said, or stress. Try new pairs with real sound first.

Use plain words only, with no numbers, hyphens or short forms, so that Azure's words can be matched with ours.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Pair:
    names: dict[str, str]  # The two sounds, as Azure writes them and as the page does.
    tip: str
    vowels: bool = False  # They are only told apart in words of one syllable. See swaps.py.


@dataclass(frozen=True)
class SoundSet:
    name: str
    sentences: tuple[str, ...]  # Words between stars are the ones it is about. Without stars, it is about every word.
    pairs: tuple[Pair, ...]
    tip: str = ""


S_SH = Pair(
    {"s": "S", "ʃ": "SH"},
    "For S, smile a little and keep your tongue close to your teeth. For SH, make your lips round and pull your tongue back.",
)
Z_J = Pair(
    {"z": "Z", "dʒ": "J"},
    "Z is a long, buzzing S, and your tongue never blocks the air. For J, your tongue touches the top of your mouth first.",
)
F_P = Pair(
    {"f": "F", "p": "P"},
    "For F, your top teeth rest on your lower lip and the air keeps moving. For P, close both lips, then let go.",
)
I_EE = Pair(
    {"ɪ": "a short I", "i": "a long EE"},
    "Hold the long one, as in sheep and leave. Keep the short one quick, as in ship and live.",
    vowels=True,
)
CH_SH = Pair(
    {"tʃ": "CH", "ʃ": "SH"},
    "For CH, your tongue touches the top of your mouth first, then lets go. For SH, it never touches, and the air keeps moving.",
)
B_V = Pair(
    {"b": "B", "v": "V"},
    "For B, close both lips, then let go. For V, your top teeth rest on your lower lip and the sound keeps going.",
)
L_R = Pair(
    {"l": "L", "ɹ": "R"},
    "For L, the tip of your tongue stays behind your top teeth. For R, it does not stay there.",
)
E_A = Pair(
    {"ɛ": "the E in bed", "æ": "the A in bad"},
    "Open your mouth wider for the A in bad than for the E in bed.",
    vowels=True,
)
U_A = Pair(
    {"ʌ": "the U in cut", "æ": "the A in cat"},
    "For the U in cut, keep your mouth relaxed and half open. For the A in cat, open it wide and push your tongue forward.",
    vowels=True,
)
PAIRS = (S_SH, Z_J, F_P, I_EE, CH_SH, B_V, L_R, E_A, U_A)


def _about(name: str, pair: Pair, *sentences: str) -> SoundSet:
    return SoundSet(name, sentences, (pair,), pair.tip)


SETS = {
    "s-sh": _about(
        "S and SH",
        S_SH,
        "*She* *sent* the *shirt* back to the *shop*.",
        "The *ship* brings *sugar* and *salt*.",
        "*Sit* in the *shade* and eat your *snack*.",
        "I am *sure* the *station* is *safe*.",
        "He *showed* us the *same* *shoes*.",
        "*She* was *seven* when *she* *saw* *snow*.",
        "Please *shut* the *shop* at *six*.",
        "The *soup* is in the *shiny* *dish*.",
    ),
    "z-j": _about(
        "Z and J",
        Z_J,
        "The *zoo* is *busy* in *January*.",
        "*Just* add a *zero* at the end.",
        "These *jeans* have a broken *zip*.",
        "I *use* a *jug* for the *juice*.",
        "The *judge* gave us a *prize*.",
        "My *job* is *easy* but the days are long.",
        "*Jaya* found a *puzzle* in the *garage*.",
        "The *music* on this *stage* is *amazing*.",
    ),
    "f-p": _about(
        "F and P",
        F_P,
        "*Please* *fill* in the *form*.",
        "My *father* *paid* the *full* *fee*.",
        "The *photo* is on my *phone*.",
        "*Put* the *coffee* near the *fan*.",
        "*Fifty* *people* came on *Friday*.",
        "The *food* at the *party* was *perfect*.",
        "I *prefer* a *flat* near the *park*.",
        "*Four* *friends* *played* *football* in the *field*.",
    ),
    "i-ee": _about(
        "Short I and long EE",
        I_EE,
        "The *ship* was carrying *sheep*.",
        "They *live* here but *leave* on Monday.",
        "*Fill* the glass and *feel* how cold it is.",
        "Please *sit* in this *seat*.",
        "*Eat* a *bit* of the *cheese*.",
        "The *green* *leaf* fell in the *sink*.",
        "He *hit* the ball and *beat* the other *team*.",
        "I need *deep* *sleep* when I am *sick*.",
    ),
    "ch-sh": _about(
        "CH and SH",
        CH_SH,
        "The *chair* is in the *shop*.",
        "I *watch* the *children* *wash* the *shirts*.",
        "*Choose* the *cheap* *shoes*.",
        "My *teacher* *should* *teach* us more.",
        "We *share* the *chips* and the *cheese*.",
        "*Check* the *change* at the *shop*.",
        "*Which* *dish* is for the *chief*?",
        "He *reached* the *ship* with the *cash*.",
    ),
    "b-v": _about(
        "B and V",
        B_V,
        "The *bus* is *behind* the *van*.",
        "We *live* *above* the *bank*.",
        "My *brother* *voted* for the *best* singer.",
        "These *vegetables* are *very* *big*.",
        "We *visit* the *village* by *boat*.",
        "I *have* a *job* in the *valley*.",
        "The *bell* rings at *seven* *every* day.",
        "*Drive* *over* the *bridge*.",
    ),
    "l-r": _about(
        "L and R",
        L_R,
        "The *light* is on the *right*.",
        "*Please* *read* the *long* *letter*.",
        "The *glass* *fell* on the *grass*.",
        "We *really* *like* this *road*.",
        "It *rained* *all* day in *Delhi*.",
        "The *train* was *late* *last* *Friday*.",
        "*Collect* the *red* *folder* from my *room*.",
        "The *lake* is on the *wrong* *road*.",
    ),
    "e-a": _about(
        "E in bed and A in bad",
        E_A,
        "The *pen* is in the *black* *bag*.",
        "His *bad* *back* kept him in *bed*.",
        "My *best* *friend* *sat* on the *mat*.",
        "*Ten* *men* came in a *van*.",
        "*Send* me the *map* and the *plan*.",
        "The *fat* *cat* *slept* on the *desk*.",
        "I *left* my *hat* on the *step*.",
        "The *red* *pan* is on the *shelf*.",
    ),
    "u-a": _about(
        "U in cut and A in cat",
        U_A,
        "The *cat* *jumped* in the *mud*.",
        "*Run* to the *bus* *stand*.",
        "The *cup* is in the *black* *bag*.",
        "We *ran* *back* for *lunch*.",
        "The *match* was so *much* *fun*.",
        "My *son* *sat* in the *sun*.",
        "*Pack* the *nuts* and the *jam*.",
        "There is *dust* on the *black* *fan*.",
    ),
    "interview": SoundSet(
        "Job interviews",
        (
            "I finished my degree in physics last year.",
            "My biggest strength is that I stay calm under pressure.",
            "I fixed the problem before the project was finished.",
            "I am sure that I can do this job well.",
            "In five years I see myself leading a small team.",
            "Please tell me what a usual day is like in this position.",
        ),
        PAIRS,
    ),
    "office": SoundSet(
        "At the office",
        (
            "Shall we shift the meeting to Friday?",
            "I will share the first draft before lunch.",
            "Please send me the final file when it is ready.",
            "The client has asked for a few small changes.",
            "I am stuck on this issue and need some help.",
            "Can you speak up, please? The signal is poor.",
        ),
        PAIRS,
    ),
    "introduce": SoundSet(
        "Introduce yourself",
        (
            "I live with my parents and my sister.",
            "I study science at a college near my home.",
            "In my free time I play football and listen to music.",
            "My friends say that I am a patient person.",
            "I grew up in a small place near the sea.",
            "I speak three languages and I wish to learn more.",
        ),
        PAIRS,
    ),
    "phone": SoundSet(
        "On the phone",
        (
            "Hello, may I please speak to the manager?",
            "Sorry, I missed the first part of that.",
            "Could you spell your surname for me, please?",
            "I am calling about the job in your office.",
            "Please leave a message and I will phone you back.",
            "Is this a good time to speak for five minutes?",
        ),
        PAIRS,
    ),
    "shopping": SoundSet(
        "Shopping",
        (
            "How much is this shirt in a bigger size?",
            "These shoes do not fit me, so I wish to exchange them.",
            "Is the price fixed or can you give me a discount?",
            "Please give me half a kilo of fresh fish.",
            "I lost the receipt but I paid by phone.",
            "The shop shuts at six on Sundays.",
        ),
        PAIRS,
    ),
    "travel": SoundSet(
        "Travel",
        (
            "Which platform does the train to Jaipur leave from?",
            "Please stop near the petrol pump on the left.",
            "I missed my flight because the taxi was slow.",
            "Is this seat free, or is someone sitting here?",
            "We need to reach the station before seven.",
            "The bus was full, so I stood for sixty minutes.",
        ),
        PAIRS,
    ),
    "food": SoundSet(
        "Food",
        (
            "I prefer coffee with less sugar.",
            "This fish is fresh but a bit spicy for me.",
            "Shall we share a pizza and some juice?",
            "First, chop the onions and fry them for five minutes.",
            "My mother puts fresh peas in the soup.",
            "Please pass me the salt and a spoon.",
        ),
        PAIRS,
    ),
    "health": SoundSet(
        "At the doctor",
        (
            "I feel dizzy when I stand up fast.",
            "I have had a fever since Saturday.",
            "My left shoulder is stiff and it hurts to lift things.",
            "Should I take this pill before or after food?",
            "I slipped on the stairs and hit my knee.",
            "I sleep only five hours most nights.",
        ),
        PAIRS,
    ),
}
