"""Small, bounded Bangla observation parser; statements are not diagnoses."""

import re
import unicodedata


def normalize(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFC", text).lower()
        if not c.isspace()
        and not unicodedata.category(c).startswith("P")
        and c not in "্\u200c\u200d"
    )


def soil_observation(text, allow_short=False):
    """Return dry/wet, unknown for uncertainty, or None for no observation.

    A question in a *later clause* must not erase an earlier statement. Short
    answers require a matching crop/district irrigation context. Negation never
    establishes the opposite state, and contradictory statements stay unknown.
    """
    states = set()
    uncertain = False
    for match in re.finditer(r"([^।.!?！？,;；:\n]+)([।.!?！？,;；:\n]*)", text):
        clause, punctuation = match.groups()
        n = normalize(clause)
        if "মাটি" not in n and (
            not allow_short or any(w in n for w in ["পাতা", "ফল", "গাছ", "কাপড়", "কাপড়"])
        ):
            continue
        dry = re.search(
            "|".join(map(normalize, ["শুকনো", "শুকনা", "শুষ্ক", "শুস্ক", "শুকিয়ে", "শুকিয়ে"])), n
        )
        wet = re.search("ভেজা|ভিজা|ভিজে", n)
        if not dry and not wet:
            continue
        predicate = dry or wet
        tail = n[predicate.end() :]
        next_action = any(normalize(w) in tail for w in ["কী করব", "কি করব", "কী করা", "কি করা"])
        if (
            (dry and wet)
            or any(
                normalize(w) in n
                for w in [
                    "নাকি",
                    "যদি",
                    "থাকলে",
                    "হলে",
                    "হয়তো",
                    "হয়তো",
                    "সম্ভবত",
                    "মাটি কি",
                    "মাটি কী",
                    "কি শুক",
                    "কী শুক",
                    "কি ভেজ",
                    "কী ভেজ",
                    "বুঝব",
                    "জানব",
                ]
            )
            or re.match("নয়|নয়|না|নেই|নাই", tail)
            or (any(c in punctuation for c in "?？") and not next_action)
        ):
            uncertain = True
            continue
        states.add("dry" if dry else "wet")
    if len(states) == 1 and not uncertain:
        return states.pop()
    return "unknown" if states or uncertain else None
