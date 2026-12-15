"""The same validated climate workflow serves the public API and MCP."""

import uuid

from services.api import weather as provider
from services.api.advisory import advise
from services.api.schemas import ImageStatus, Result, Weather


async def district_weather(district_id, settings, calendar_day=None):
    if not settings.weather_enabled:
        return Weather(status="disabled")
    if calendar_day is None:
        return await provider.forecast(district_id)
    return await provider.forecast(district_id, calendar_day=calendar_day)


async def climate_advisory(data, settings):
    weather = await district_weather(data.district_id, settings)
    knowledge, cards, sources, ai = await advise(data, settings, weather)
    return Result(
        crop=data.crop,
        growth_stage=data.growth_stage,
        request_id=str(uuid.uuid4()),
        message_bn="পূর্বাভাস ও জমির তথ্য থেকে শর্তসাপেক্ষ সতর্কতা; রোগ নির্ণয় নয়।",
        observations=data.symptoms,
        district_id=data.district_id,
        image=ImageStatus(
            status="not_provided",
            message_bn="এই সেবায় ছবি আপলোড করা যায় না। ফসল ও জমির তথ্য থেকে নির্দেশনা সাজানো হয়েছে।",
        ),
        ai=ai,
        advice=cards,
        sources=sources,
        weather=weather,
        next_steps_bn=[
            "লক্ষণ বাড়লে বা একাধিক গাছে ছড়ালে স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তাকে জানান।",
            "দিনের আলোতে পাতার দুই পাশ ও পুরো গাছের ছবি রাখুন, যাতে বিশেষজ্ঞকে দেখাতে পারেন।",
        ]
        if data.symptoms
        else [
            "পূর্বাভাস ও আপনার মাঠের অবস্থা না মিললে স্থানীয় কৃষি সম্প্রসারণ কর্মকর্তার পরামর্শ নিন।",
        ],
        limitations_bn=[
            "পূর্বাভাস জেলার নির্দিষ্ট স্থানের; আপনার জমিতে মাপা আবহাওয়া নয়।",
            "পূর্বাভাস অনিশ্চিত; সব সময়ের তথ্য নাও পাওয়া যেতে পারে।",
            "করণীয় আপনার দেওয়া ফসল ও বৃদ্ধির ধাপের ভিত্তিতে; জমির অবস্থা মিলিয়ে দেখুন।",
            "প্রাথমিক নির্দেশনা; কৃষি বিশেষজ্ঞের পর্যালোচনা বাকি।",
        ]
        + (["লক্ষণ থেকে রোগ, পোকা বা পুষ্টির ঘাটতি নিশ্চিত করা হয় না।"] if data.symptoms else []),
        knowledge_version=knowledge["version"],
    )
