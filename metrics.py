"""Objective text-quality metrics computed locally (no LLM, no dependencies)."""

import re


def _count_syllables(word: str) -> int:
    word = word.lower()
    word = re.sub(r"[^a-z]", "", word)
    if not word:
        return 0
    vowels = "aeiouy"
    count = 0
    prev_was_vowel = False
    for ch in word:
        is_vowel = ch in vowels
        if is_vowel and not prev_was_vowel:
            count += 1
        prev_was_vowel = is_vowel
    if word.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)


def text_metrics(text: str) -> dict:
    """Return word count, sentence count, Flesch reading ease, and read time."""
    # Strip markdown noise so counts reflect prose, not syntax.
    clean = re.sub(r"[#*_`>\-\[\]()]", " ", text)
    words = re.findall(r"[A-Za-z']+", clean)
    sentences = re.split(r"[.!?]+", clean)
    sentences = [s for s in sentences if s.strip()]

    word_count = len(words)
    sentence_count = max(len(sentences), 1)
    syllables = sum(_count_syllables(w) for w in words)

    if word_count == 0:
        readability = 0.0
    else:
        readability = (
            206.835
            - 1.015 * (word_count / sentence_count)
            - 84.6 * (syllables / word_count)
        )
        readability = round(max(0.0, min(100.0, readability)), 1)

    return {
        "words": word_count,
        "sentences": sentence_count,
        "readability": readability,
        "reading_time_min": max(1, round(word_count / 200)),
    }
