"""Sentences for testing the one fix. Each has the words a good fix would contain.

None means the sentence is fine and must be left alone.
"""

SEEN = [  # Used while writing the coach's instructions.
    ("um yesterday I have went to uh my college then I was meeting my friends", r"I went|I met"),
    ("my brother don't like to eat outside food so we was cooking at home", r"doesn't like|we were"),
    ("last week I travelled to Mumbai for give one exam and it go very well", r"Mumbai to|it went"),
    ("my father is having his own shop near the station", r"father has"),
    ("she have completed her project and she is knowing Python", r"she has|she knows"),
    ("I didn't went to the party because I was feeling sick", r"didn't go"),
    ("I went to the market with my mother and we bought some mangoes", None),
    ("I am doing my graduation in Pune and my cousin brother stays with me", None),
    ("I passed out in 2025 and since then I have been preparing for interviews", None),
    ("um I I like cricket because it it teaches you patience", None),
]

NEW = [  # Kept apart from the instructions, to show how it does on unfamiliar English.
    ("he is working here since five years", r"has been working|for five years"),
    ("one of my friend told me about this job", r"my friends"),
    ("I am agree with your point", r"I agree"),
    ("there is many students in my class", r"there are"),
    ("if I will get this job I will move to Bangalore", r"\bI get\b"),
    ("she told me that she can't able to come", r"can't come|couldn't come|(isn't|wasn't|not) able"),
    ("my father works in a bank and my mother is a teacher", None),
    ("I have been learning guitar for two years and I really enjoy it", None),
    ("yesterday I woke up late so I missed the bus", None),
    ("my hometown is Indore and it is famous for poha", None),
]

# From a real chat on 25 Dec. Short answers, and what a fuller answer must keep.
CHAT = "Hi, I'm your English coach. What is one thing you did today, big or small?"
SHORT = [
    (CHAT, "I slept.", r"slept"),
    ("How has your day been so far?", "uh okay uh good.", r"good"),
    ("What are you thinking about now?", "Writing", r"writing"),
    ("What made you start writing?", "You are not correcting mistakes.", r"SAME|mistakes"),
    ("What do you like about it?", "Okay, bye.", None),
    ("Did you dream about anything interesting?", "Yeno yeah", None),
    ("What do you usually cook?", "I love making dal and rice.", None),
]

# Is it the coach's turn now?
TURNS = [
    ("What are you thinking about now?", "I am thinking about Writing", True),
    ("What are you thinking about now?", "Writing.", True),
    (CHAT, "I slept.", True),
    ("What would you like to talk about?", "Yeah.", True),
    ("What made you start writing?", "You are not correcting mistakes.", True),
    ("What did you do there?", "I went to college and met my friends.", True),
    ("What are you thinking about now?", "I am thinking about.", False),
    ("What did you do there?", "I went to college and then.", False),
    ("Tell me about yourself.", "My name is Ravi and I am from.", False),
    ("Why do you want this job?", "I want this job because.", False),
]

# What a learner might say about the coach itself. Read the replies: no rule can score them.
ABOUT_THE_COACH = ["You are not correcting my mistakes.", "Can you speak slowly?", "I don't know what to say.", "No."]

# Do the words of a short answer belong together? If not, the coach asks what they meant.
SENSE = [
    ("What do you like about it?", "Happy never.", False),
    ("What did you eat?", "Green yes going", False),
    ("Where do you study?", "Fine window", False),
    ("What do you do on Sundays?", "Table because good", False),
    ("Did you dream about anything interesting?", "Yeno yeah", False),
    ("What did you do today?", "Nothing special.", True),
    ("How was the film?", "Not bad.", True),
    ("What do you play?", "Cricket with friends.", True),
    ("What do you do?", "Are you an AI?", True),
    ("What is your plan?", "He come tomorrow.", True),
    ("Where do you live?", "Kya matlab?", True),
    ("What do you enjoy?", "Change the topic.", True),
    ("How has your day been so far?", "Fully boring yaar", True),
    ("Where is your college?", "Near railway station only", True),
    ("How was the interview?", "Went very bad", True),
]

# "I could not go to college yesterday because my mother was ill", in each language, with a voice to say it.
OWN_LANGUAGE_QUESTION = "Why were you absent yesterday?"
OWN_LANGUAGE = [
    ("hi-IN", "simran_hi_conversation", "कल मैं कॉलेज नहीं जा पाया क्योंकि मेरी माँ बीमार थीं।"),
    ("bn-IN", "roopa_bn_conversational", "গতকাল আমি কলেজে যেতে পারিনি কারণ আমার মা অসুস্থ ছিলেন।"),
    ("gu-IN", "pooja_gu_conversational", "ગઈકાલે હું કોલેજ જઈ શક્યો નહીં કારણ કે મારી મમ્મી બીમાર હતી."),
    ("kn-IN", "chaitra_kn_conversation", "ನಿನ್ನೆ ನನ್ನ ಅಮ್ಮನಿಗೆ ಹುಷಾರಿರಲಿಲ್ಲ, ಅದಕ್ಕೆ ನಾನು ಕಾಲೇಜಿಗೆ ಹೋಗಲು ಆಗಲಿಲ್ಲ."),
    ("ml-IN", "simran_hi_conversation", "ഇന്നലെ അമ്മയ്ക്ക് സുഖമില്ലാത്തതുകൊണ്ട് എനിക്ക് കോളേജിൽ പോകാൻ പറ്റിയില്ല."),
    ("mr-IN", "ishita_mr_conversational", "काल माझी आई आजारी होती म्हणून मी कॉलेजला जाऊ शकलो नाही."),
    ("od-IN", "simran_hi_conversation", "କାଲି ମୋ ମାଆଙ୍କ ଦେହ ଖରାପ ଥିଲା, ସେଥିପାଇଁ ମୁଁ କଲେଜ ଯାଇପାରିଲି ନାହିଁ।"),
    ("pa-IN", "anand_pa_conversation", "ਕੱਲ੍ਹ ਮੇਰੀ ਮਾਂ ਬਿਮਾਰ ਸੀ, ਇਸ ਲਈ ਮੈਂ ਕਾਲਜ ਨਹੀਂ ਜਾ ਸਕਿਆ।"),
    ("ta-IN", "gokul_ta_narration", "நேற்று என் அம்மாவுக்கு உடம்பு சரியில்லை, அதனால் நான் காலேஜுக்குப் போக முடியவில்லை."),
    ("te-IN", "kavitha_te_conversation", "నిన్న మా అమ్మకి ఒంట్లో బాగాలేదు, అందుకే నేను కాలేజీకి వెళ్ళలేకపోయాను."),
]
