"""Canonical Bangla text and a closed grammar for a current soil observation."""

import re
import unicodedata


def canonical(text):
    text = unicodedata.normalize("NFC", text).casefold()
    text = text.translate(
        str.maketrans({"？": "?", "！": "!", "；": ";", "\u200c": "", "\u200d": ""})
    )
    return " ".join(text.split())


def normalize(text):
    """Loose matching for refusal/clarification hints only."""
    return "".join(
        c for c in canonical(text) if c.isalnum() or unicodedata.category(c)[0] == "M"
    ).replace("্", "")


def words(text):
    return "".join(
        c if unicodedata.category(c)[0] in "LMN" else " " for c in canonical(text)
    ).split()


def grammar(pattern):
    return re.compile(unicodedata.normalize("NFC", pattern))


SPOKEN_PREFIX = grammar(r"(?:ভাই|আপা|দয়া করে|একটু বলুন|আমার)(?:, *| +)")
SPOKEN_SUFFIX = grammar(r"(?:, *| +)(নাকি|একটু বলবেন|জানতে চাই)([?।!]?)$")


def spoken_candidate(text):
    """Remove only whole edge phrases from canonical text, never internal clauses."""
    body = text
    for _ in range(4):
        prefix = SPOKEN_PREFIX.match(body)
        if not prefix:
            break
        body = body[prefix.end() :]
    suffix = SPOKEN_SUFFIX.search(body)
    if suffix:
        return body[: suffix.start()] + suffix[2], suffix[1]
    return body, None


SOIL = r"(?:মাটি|মাটিটা|মাটিটি|মাটিখানা) "
MODIFIER = r"(?:(?:এখন|এখনও|এখনো|একদম|বেশ|খুব|একটু|পুরোপুরি) )*"
DRY = r"শুকনো|শুকনা|শুষ্ক|শুস্ক|শুকিয়েছে|শুকিয়ে গেছে"
WET = r"ভেজা|ভিজা|ভিজে আছে"
STATE = rf"(?:(?P<dry>{DRY})|{WET})"
ACTION = r"(?:(?:কি|কী) কর(?:ব|বো)|(?:সেচ|পানি|জল) (?:দেব|দেবো|দিব|দিবো)(?: কি(?: না)?)?)"
# A question mark is permitted on the action, never on the observation.
ENDING = rf"(?:[।.!;,]? +{ACTION}[?।.!]?|[।.!]?)"
STATEMENT = grammar(SOIL + MODIFIER + STATE + ENDING)
SHORT_REPLY = grammar(MODIFIER + STATE + ENDING)
UNCERTAIN_SOIL = grammar(
    rf"(?:{SOIL}{MODIFIER}{STATE}"
    r"(?: (?:হবে )?(?:কিনা|কি না) (?:জানি না|বুঝতে পারছি না)"
    rf"|,? নাকি (?:{DRY}|{WET}) (?:জানি না|বুঝতে পারছি না)"
    r"|[।,] (?:ভুলও হতে পারে|(?:তবে |কিন্তু )?(?:নিশ্চিত নই|এটা শুধু অনুমান)))"
    r"|মাটির অবস্থা (?:অজানা|বুঝতে পারছি না))" + ENDING
)


def soil_observation(text, allow_short=False):
    match = STATEMENT.fullmatch(text)
    if match is None and allow_short:
        match = SHORT_REPLY.fullmatch(text)
    if match is not None:
        return "dry" if match["dry"] else "wet"
    return None
