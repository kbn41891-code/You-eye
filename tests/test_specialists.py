from hive import specialists


def test_word_match_ignores_case_and_punctuation():
    assert specialists.words("The Hive, tested!") == ["the", "hive", "tested"]


def test_test_sentence_has_no_numbers():
    # numbers make transcripts ambiguous ("seven forty two" vs "742"): a past false failure (ledger correction)
    assert not any(ch.isdigit() for ch in specialists.SENTENCE)
    assert not any(w in specialists.words(specialists.SENTENCE) for w in ("one", "two", "seven", "forty"))
