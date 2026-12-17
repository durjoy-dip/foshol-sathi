"""Whole-turn admission grammar for the advisory assistant.

Only these productions authorize retrieval. Unknown words, clauses, symbols or
qualifiers leave the turn unparsed, regardless of any recognizable keywords.
"""

import re
from dataclasses import dataclass
from datetime import date
from itertools import pairwise

from services.api.observations import (
    ACTION,
    UNCERTAIN_SOIL,
    canonical,
    grammar,
    soil_observation,
    spoken_candidate,
    words,
)
from services.api.registry import CROPS

NAMES = {
    "tomato": ("টমেটো", "টমাটো", "টম্যাটো", "টমেট", "tomato"),
    "aman": ("আমনধান", "আমন", "ধান", "aman", "rice"),
    "potato": ("আলু", "potato"),
    "outside": (
        "বোরোধান",
        "বোরো",
        "আউশধান",
        "আউশ",
        "মিষ্টিআলু",
        "মিঠাআলু",
        "বেগুন",
        "কাঁচামরিচ",
        "মরিচ",
        "গম",
        "ভুট্টা",
        "আম",
        "পেঁয়াজ",
        "সরিষা",
        "পাট",
        "শসা",
        "লাউ",
        "ডাল",
        "maize",
        "corn",
        "wheat",
    ),
}
HEAD = r"(?:-?(?:গাছপালা|গাছ|খেত|ক্ষেত|জমি|বাগান|চারা|বীজতলা|বীজ|পাতা|শাক|লতা|ফুল|ফল|ফসল|চাষ))?"
INFLECTION = r"(?:খানা|খানি|গুলো|গুলি|গুলা|সমূহ|টা|টি)?(?:য়ের|য়ে|য়|ের|তে|কে|ে|র)?(?:ও|ই)?"
CROP_WORD = {
    crop: grammar("(?:" + "|".join(names) + ")" + HEAD + INFLECTION)
    for crop, names in NAMES.items()
}


def crop_mismatch(text, crop):
    terms = words(text)
    return any(
        pattern.fullmatch(term)
        for term in terms
        for other, pattern in CROP_WORD.items()
        if other != crop
    ) or any(
        left in (canonical("মিষ্টি"), "মিঠা") and CROP_WORD["potato"].fullmatch(right)
        for left, right in pairwise(terms)
    )


@dataclass(frozen=True)
class Intent:
    topic: str
    named_crop: bool = False
    soil: str | None = None
    period: str | date | None = None


# The crop can qualify a template. A new noun or modifier in any other
# position is significant and cannot be discarded.
PLACE = r"(?:(?:জমিতে|ক্ষেতে|খেতে|গাছে|গোড়ায়) )?"
WHAT = r"(?:কি|কী)"
HOW = r"(?:কিভাবে|কীভাবে)"
GIVE = r"(?:দেব|দেবো|দিব|দিবো)"
TAKE = r"(?:নেব|নেবো|নিব|নিবো)"
QUESTIONS = {
    "irrigation": grammar(
        rf"{PLACE}(?:সেচের আগে {WHAT} দেখবো?|সেচ {HOW}(?: {GIVE})?|"
        rf"(?:তাহলে )?(?:কখন (?:পানি|জল|সেচ) {GIVE}|"
        rf"(?:সেচ|পানি|জল) (?:কখন {GIVE}|{GIVE} কখন|{GIVE}(?: {WHAT})?)))"
    ),
    "waterlogging": grammar(
        PLACE + r"(?:(?:পানি|জল) (?:জমেছে|জমে আছে|জমে থাকলে|জমে গেলে|আটকে আছে|দাঁড়িয়ে আছে)|"
        r"জলাবদ্ধতা হয়েছে)(?:[।,]? (?:সেচের আগে )?" + ACTION + r")?"
    ),
    "season": grammar(rf"শীতকালে যত্ন {HOW} {TAKE}"),
    "symptom": grammar(
        rf"(?:পাতা হলুদ হচ্ছে কেন|রোগ হয়েছে {WHAT} করবো?|"
        rf"পাতায় (?:বাদামি )?দাগ হয়েছে[।,]? {WHAT} করবো?)"
    ),
    "pest": grammar(rf"{PLACE}(?:পোকা লেগেছে|পোকার আক্রমণ হলে)[।,]? {WHAT} করবো?"),
    "soil": grammar(rf"মাটি প্রস্তুত করবো? {HOW}"),
    "harvest": grammar(r"(?:কখন তুলবো?|ফসল সংগ্রহ কখন করবো?)"),
}

RAIN = r"(?:বৃষ্টি|বৃস্টি)"
WEATHER_QUESTIONS = {
    "rain": grammar(
        rf"{PLACE}(?:তাহলে )?(?:{RAIN} (?:হবে(?: {WHAT})?|হলে {WHAT} (?:করবো?|সাবধানতা {TAKE}))|"
        rf"বৃষ্টির জন্য {WHAT} সাবধানতা {TAKE}|(?:বৃষ্টির )?পূর্বাভাস(?: বল(?:ুন|বেন)| দিন)?)"
    ),
    "temperature": grammar(rf"(?:তাহলে )?(?:গরম কেমন হবে|তাপমাত্রা কেমন হবে|গরমে চারা লাগাবো? {HOW})"),
}
TOMORROW = r"আগা(?:মী|মি) ?কাল(?:কে|ের|ে)?"
GENERAL = grammar(
    r"(?:(?:পরবর্তী সময়ের|আবহাওয়ার) )?(?:সাধারণ|স্বল্পমেয়াদি|স্বল্পমেয়াদী) (?:আবহাওয়ার )?পূর্বাভাস(?: দিন)?"
)
MONTHS = tuple(
    map(
        canonical,
        [
            "জানুয়ারি",
            "ফেব্রুয়ারি",
            "মার্চ",
            "এপ্রিল",
            "মে",
            "জুন",
            "জুলাই",
            "আগস্ট",
            "সেপ্টেম্বর",
            "অক্টোবর",
            "নভেম্বর",
            "ডিসেম্বর",
        ],
    )
)
DATE = grammar(
    r"(?:(?P<iso>[0-9০-৯]{4}-[0-9০-৯]{2}-[0-9০-৯]{2})|"
    r"(?P<local>[0-9০-৯]{1,2}/[0-9০-৯]{1,2}/[0-9০-৯]{4})|"
    r"(?P<day>[0-9০-৯]{1,2}) (?P<month>" + "|".join(MONTHS) + r") (?P<year>[0-9০-৯]{4}))"
    r"(?= |$)"
)
TOMORROW_PREFIX = grammar(TOMORROW + r"(?= |$)")
FOLLOWUP = grammar(r"(?:তাহলে|তারপর|আর) (?:কি|কী) কর(?:ব|বো)")
ACTION_END = grammar(r" " + ACTION + r"[?।.!]?$")


def forecast_intent(body, named):
    if GENERAL.fullmatch(body):
        return Intent("period_choice", named, period="rolling")
    period = None
    marker = TOMORROW_PREFIX.match(body)
    if marker:
        period = "tomorrow"
    else:
        marker = DATE.match(body)
        if marker:
            try:
                if marker["iso"]:
                    year, month, day = map(int, marker["iso"].split("-"))
                elif marker["local"]:
                    day, month, year = map(int, marker["local"].split("/"))
                    if 1 <= day <= 12 and day != month:
                        return Intent("invalid_period", named)
                else:
                    year = int(marker["year"])
                    month = MONTHS.index(marker["month"]) + 1
                    day = int(marker["day"])
                period = date(year, month, day)
            except ValueError:
                return Intent("invalid_period", named)
    if marker:
        body = body[marker.end() :].lstrip()
        if not body:
            return Intent("period_choice", named, period=period)
    for topic, pattern in WEATHER_QUESTIONS.items():
        if pattern.fullmatch(body):
            return Intent(topic, named, period=period)
    return None


def interpret(text, crop, *, short_soil=False):
    text = canonical(text)
    if crop_mismatch(text, crop):
        return Intent("mismatch")
    original = _parse(text, crop, short_soil)
    if original.topic != "unparsed":
        return original

    body, suffix = spoken_candidate(text)
    if not body or body == text or crop_mismatch(body, crop):
        return original
    candidate = _parse(body, crop, short_soil)
    if candidate.topic in {"unparsed", "confirm_crop"}:
        return original
    # “মাটি শুকনো নাকি” must never confirm moisture, even in a follow-up.
    if suffix == "নাকি" and candidate.topic not in {"rain", "temperature", "soil_confirmation"}:
        return original
    # Requests to tell the farmer the field condition need clarification.
    if (
        (candidate.soil or candidate.topic == "waterlogging")
        and (suffix or "একটু বলুন" in text)
        and not ACTION_END.search(body)
    ):
        return original
    return candidate


def _parse(text, crop, short_soil):
    label = canonical(CROPS[crop]["label_bn"])
    if text.rstrip("।") == "নির্বাচিত ফসল " + label:
        return Intent("confirm_crop", True)
    if crop == "aman":
        text = re.sub(r"^আমন ধান", "আমনধান", text)
    # The existing season suggestion places the crop after the season.
    season = text.startswith("শীতকালে ")
    if season:
        text = text.removeprefix("শীতকালে ")
    first, _, rest = text.partition(" ")
    named = bool(CROP_WORD[crop].fullmatch(first))
    body = rest if named else text
    if season:
        body = "শীতকালে " + body
    soil = soil_observation(body, allow_short=short_soil and not named)
    if soil:
        return Intent("irrigation", named, soil)
    if UNCERTAIN_SOIL.fullmatch(body):
        return Intent("soil_confirmation", named)
    # Keep internal punctuation intact. Only the final terminator is optional.
    body = body.removesuffix("?").removesuffix("।").removesuffix("!")
    for topic, pattern in QUESTIONS.items():
        if pattern.fullmatch(body):
            return Intent(topic, named)
    if FOLLOWUP.fullmatch(body):
        return Intent("followup", named)
    return forecast_intent(body, named) or Intent("unparsed", named)
