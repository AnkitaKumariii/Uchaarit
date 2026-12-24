from server.delivery import Word, measure
from server.fixes import Change, changes, tidy
from server.voice import _without_wav_header, sentences


def words(*spans):
    return [Word(text, start, end) for text, start, end in spans]


def test_delivery_counts_pauses_and_fillers():
    result = measure(
        words(("Um,", 0.0, 0.2), ("I", 1.2, 1.3), ("like", 1.4, 1.7), ("cricket.", 3.0, 3.5))
    )
    assert result.long_pauses == 2
    assert result.longest_pause == 1.3
    assert result.fillers == 1
    assert result.words == 3
    assert result.words_between_pauses == 1.0


def test_delivery_copes_with_missing_times():
    assert measure([]) is None
    assert measure(words(("hello", None, None))) is None
    assert measure(words(("a", 0.0, 0.1), ("b", None, None), ("c", 0.2, 0.3))).words == 3


def test_finds_the_words_that_changed():
    answer = "um yesterday I I have went to uh my college then I was meeting my friends."
    corrected = "Um, yesterday I went to my college. Then I met my friends."
    assert changes(answer, corrected) == [
        Change("I have went", "I went"),
        Change("I was meeting my", "I met my"),
    ]


def test_finds_missing_words_and_changes_at_the_ends():
    assert changes("I bought new phone", "I bought a new phone") == [Change("bought new", "bought a new")]
    assert changes("He go", "He goes") == [Change("He go", "He goes")]


def test_a_change_can_be_put_back_into_the_answer():
    answer = "Um, yesterday I I have went to, uh, my college."
    (change,) = changes(answer, "Yesterday I went to my college.")
    assert tidy(answer).replace(change.said, change.better) == "yesterday I went to my college"


def test_same_words_mean_no_change():
    assert changes("um I like it it's nice", "I like it. It's nice!") == []
    assert changes("we don’t know", "We don't know.") == []


def test_a_full_rewrite_is_not_one_fix():
    assert changes("a b c d e f g h i j k l", "m n o p q r s t u v w x") == []


async def test_text_is_spoken_one_sentence_at_a_time():
    async def pieces():
        for piece in ["That ", "sounds fun", "! What", " did you", " do?"]:
            yield piece

    assert [s async for s in sentences(pieces())] == ["That sounds fun!", "What did you do?"]


def test_wav_header_is_removed():
    header = b"RIFF" + bytes(32) + b"data" + bytes(4)
    assert _without_wav_header(header + b"ab") == b"ab"
    assert _without_wav_header(b"ab") == b"ab"
