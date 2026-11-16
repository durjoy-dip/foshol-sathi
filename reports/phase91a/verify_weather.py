"""Sequential real-provider audit using the application's exact forecast/cache path.

Never clears cache, bypasses cooldowns, changes coordinates or logs contact details.
Run from the repository root. Partial progress is saved after each district.
"""
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from services.api import weather
from services.api.main import Settings  # loads existing private .env
from services.api.registry import LOCATIONS

OUT = Path(__file__).parent


async def run():
    assert Settings.from_env().weather_enabled and weather.configured()
    rows = []
    for location in LOCATIONS['locations']:
        district = location['id']
        path = weather.CACHE_DIR / (district + '.json')
        before = json.loads(path.read_text()) if path.exists() else {}
        started = time.monotonic()
        result = await weather.forecast(district)
        cached = json.loads(path.read_text()) if path.exists() else {}
        row = dict(location, checked_at=datetime.now(UTC).isoformat(),
                   elapsed_seconds=round(time.monotonic()-started, 3),
                   result=result.model_dump(), http_status=cached.get('http_status'),
                   error_code=cached.get('last_error'),
                   acquisition='network_attempt' if before.get('next_request') != cached.get('next_request') else 'existing_cache_or_cooldown',
                   next_request=cached.get('next_request'), blocked=cached.get('blocked', False))
        rows.append(row)
        (OUT/'district-weather.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
        print(district, result.status, row['acquisition'], row['error_code'], flush=True)
        if cached.get('blocked') or cached.get('http_status') == 429:
            print('Provider refusal: stopping all further network attempts.', flush=True)
            break
        await asyncio.sleep(1)


if __name__ == '__main__':
    asyncio.run(run())
