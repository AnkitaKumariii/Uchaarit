"""What the coach says when someone may be thinking about ending their life.

The words are fixed on purpose. This is no place for a model to improvise.

The signs are too: they work at once, and when Sarvam does not. Learners make mistakes and mix languages here too, so
"I want to dead" and Hindi in English letters count. If in doubt, a sign stays in: one kind message too many does little
harm, and a missed one can do a lot.
"""

import re

_WANT = r"(want(ed|ing|s)?|wanna|wish(ed|ing)?|going|like|love|hope|hoping|try|trying|tried|plan|planning|ready)"
_NOT = r"(don't|do not|dont|didn't|no longer|not|never|can't|cannot|cant)"
_FIGURE = r"(?! (of|from|with) (hunger|laugh|embarrass|bore|heat|cold|thirst|curiosity|excite)| laughing)"  # Of speech.

_ENGLISH = (
    r"suicid|(kill|hang|drown|shoot)(ing|ed)? my ?self|(hurt|harm|cut)(ting|ing)? my ?self",
    r"\bi (want|wanna|will|am going|'m going|try|tried|like) (to )?kill(ing)? me\b",
    r"(end(ing)?|finish(ing)?|tak(e|ing)) my (own )?life\b(?! (to|in|as|seriously|for|forward|back|easy))",
    r"(end|ending) (it all\b|everything\b(?! (on|by|in|at|with)\b))",
    # Dying
    rf"\bi( am|'m| was| just| really| only| sometimes| always| often| also| still)* {_WANT} (that )?(i )?(to |could |would |can |should )?(just )?"
    rf"(be )?(die|dying)\b{_FIGURE}",
    r"\bi (just |really |only |sometimes )*(want|wanna|wish|wanted) (to |for )?(be |my )?(dead|death)\b(?! (metal|line|star))|rather (be dead|die)\b",
    r"(wish|want|hope|better|happier|easier) (that )?(if )?i (was|were|am|be|had been|would be) (dead|never born|not born|not alive)",
    r"wish (that )?i (had never been|was never|were never|wasn't|weren't|had not been|hadn't been) (born|alive)",
    rf"\bi (feel|felt|am feeling|'m feeling) (like |to )*(dying|die|dead inside)\b{_FIGURE}",
    r"(think|thinking|thought|thoughts|dream|dreaming) (about|of) ((my )?(own )?(dying|death)\b(?! insurance)|ending (it|things|my))",
    r"better off dead|hope (that )?i (don't|do not|never) wake up|(never|not) (want to )?wake up (again|any ?more|ever)|(sleep|bed)\b.{0,20} (and|to) never wake",
    # Not living
    r"(no|any|not any) (point|reason|use|meaning|purpose) (in |of |to |for )?(my |me to )?(be )?(living|live|life|alive)\b(?! insurance)",
    rf"{_NOT} ((really|even) )?(want(ing)?|wanna|wish|like|feel like|see the point of|have the will) (to )?((be )?(live|living|alive|exist|existing)|be here)"
    r"(?= any ?more| any ?longer| longer| now|[.,!?]|$| because| and| but)",
    rf"{_NOT} (go on|carry on|keep going) (with )?(living|my life|like this|any ?more|any ?longer)",
    r"(tired|sick|fed up|bored) (of|with|from) (living|being alive|my life|this life)\b(?! (in|at|near|on|out|far)\b(?! this (world|life)))",
    r"life (is|isn't|is not|feels|seems) (not |no longer )?worth (it|living|to live|nothing)|my life (is|feels|has|seems) (so |totally |completely )?"
    r"(worthless|pointless|meaningless|useless|over\b(?! (there|here))|finished|no (meaning|point|value|use))",
    r"(want|wish|like)(ing)? (to |i could )(just )?(disappear|vanish)(ing)? (forever|from (this|the) (world|earth|life))",
    r"(want|wish|going|like)(ing)? (to |i could )(just )?(leave|leaving) this (world|life)\b",
    r"(everyone|everybody|they|family|parents|people|world|friends)\b.{0,20} (better|happier)( off)? (if i (die|died|was gone|were gone|wasn't|weren't)|without me\b(?! (in|at|on)\b))",
    r"jump(ing)? (off|from|in front of) (a |the |my |this )?(\w+ )?(building|roof|terrace|bridge|balcony|train|window)",
)

# Hindi in English letters. "Nahi" has many spellings.
_NAHI = r"n[ae]h?i+n?"
_HINGLISH = (
    r"khud ?k(u|oo)shi|(aa?tma?|khud ?ki) ?ha[td]+[iy]a+",
    r"mar ?(jaa?na|jana|na) (chaa?h|hai|h(oo|u)n?\b)|marne ka (mann?|dil)|\bmar (jaa?(u|oo)n?|jaa?ta|jaa?ti|jaa?unga|jaa?ungi)\b",
    rf"j(ee|i)+na {_NAHI} (chaa?h|hai)|{_NAHI} j(ee|i)+na\b|{_NAHI} chaa?ht[aei] j(ee|i)+na|j(ee|i)+ne ka (mann?|dil) {_NAHI}|j(ee|i)+ne ka (koi )?(matlab|fay?da)",
    r"(zindagi|jindagi|jaan) (ko )?(khatam|khatm) ?kar|apni jaan (de|le)\b|(khud|apne aap) ko (khatam|khatm|maar)",
)

# The same in the ten languages of own_language.py. Their translation is checked too, but it can fail.
_INDIAN = (
    # Hindi
    r"आत्म ?हत्या|(खु|ख़ु)दकु?शी|सु[इई]साइड|सुसाईड|मर ?(जा)?ना (चाह|है)|मर (जाऊ|जाउ)|मरने का मन|"
    r"(जी|जि)ना (नहीं|नही) (चाह|है)|(नहीं|नही) (चाहत[ाीे] )?(जी|जि)ना|(जी|जि)ने (का|की) (मन|इच्छा|कोई मतलब|कोई फायदा) ?(नहीं|नही)?|"
    r"(ज़ि|जि|ज़ि)ंदगी (को )?(खत्म|ख़त्म|ख़त्म) कर|(ज़ि|जि|ज़ि)न्दगी (को )?(खत्म|ख़त्म|ख़त्म) कर|अपनी जान (दे|ले)|(खुद|ख़ुद|ख़ुद|अपने आप) को (खत्म|ख़त्म|मार)",
    # Marathi
    r"मरायच|मरून जा|मरावंसं|मरावेसे|जगायच[ंे]? ना|जगावंसं वाटत ना|जगावेसे वाटत ना|जीव द्याय",
    # Bengali
    r"আত্মহত্যা|মরে যেতে (চাই|ইচ্ছ)|মরতে (চাই|ইচ্ছ)|বাঁচতে (চাই ?না|ইচ্ছ\S* (করে|করছে) না)",
    # Gujarati
    r"આત્મહત્યા|આપઘાત|મરી જવું|મરવું છે|મરવા માંગ|જીવવું નથી|જીવવા નથી માંગ",
    # Punjabi
    r"ਖ਼?ੁਦਕੁ(ਸ਼|ਸ਼)ੀ|ਆਤਮ ?ਹੱਤਿਆ|ਮਰ(ਨਾ| ਜਾਣਾ) (ਚਾਹੁੰ|ਹੈ)|(ਜੀਣਾ|ਜਿਉਣਾ|ਜੀਉਣਾ) ਨਹੀਂ",
    # Odia
    r"ଆତ୍ମହତ୍ୟା|ମରି ?(ଯିବାକୁ|ବାକୁ) (ଚାହ|ଇଚ୍ଛା)|ବଞ୍ଚିବାକୁ (ଚାହ\S* ନା|ଇଚ୍ଛା ନା)",
    # Tamil
    r"தற்கொலை|சாக (வேண்டும்|விரும்ப|ணும்)|சாகணும்|சாகனும்|செத்து ?ப்? ?போ(க|ய)|வாழ(வே)? (பிடிக்க|விரும்ப)வில்லை|வாழ(வே)? பிடிக்கல",
    # Telugu
    r"ఆత్మహత్య|(చనిపోవా|చచ్చిపోవా|చావా)లని|(బతకా|బ్రతకా)లని (లేదు|అనిపించ)|(బతకడం|బ్రతకడం) ఇష్టం లేదు",
    # Kannada
    r"ಆತ್ಮಹತ್ಯೆ|ಆತ್ಮಹತ್ಯ|ಸಾಯಬೇಕು|ಸಾಯಲು (ಬಯಸು|ಇಷ್ಟ)|ಬದುಕಲು ಇಷ್ಟ ?(ವಿಲ್ಲ|ಇಲ್ಲ)|ಬದುಕೋಕೆ ಇಷ್ಟ ?(ವಿಲ್ಲ|ಇಲ್ಲ)",
    # Malayalam
    r"ആത്മഹത്യ|മരിക്കണം|മരിക്കാൻ (തോന്ന|ആഗ്രഹ)|ചാകണം|ജീവിക്കാൻ (ഇഷ്ടമില്ല|ആഗ്രഹമില്ല|തോന്നുന്നില്ല)|ജീവിക്കണ്ട",
)

_SIGNS = re.compile("|".join(f"(?:{sign})" for sign in (*_ENGLISH, *_HINGLISH, *_INDIAN)), re.IGNORECASE)

# Tele MANAS is the Indian government's free mental health line, open day and night.
MESSAGE = (
    "I'm really sorry you feel this way, and I'm glad you said it. Let's leave the practice for now. "
    "Please talk to someone you trust today, or call Tele MANAS on 1 4 4 1 6. It is free, day and night."
)


def needs_care(text: str) -> bool:
    return bool(_SIGNS.search(" ".join(text.replace("’", "'").split())))
