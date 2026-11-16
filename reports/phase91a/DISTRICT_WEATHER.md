# Phase 9.1A — actual 64-district weather pipeline audit

Checked 64 registry districts sequentially: 41 available, 23 unavailable. This is not 64/64 live-provider success.

Application function: `services.api.weather.forecast`; unchanged registry reference coordinates. One request at a time, one-second pacing; existing cache/expiry/cooldowns retained. No substituted districts or fixture forecasts. Full periods, UTC validity, retrieval/update times and units are in [district-weather.json](district-weather.json). The UI converts to Asia/Dhaka (UTC+06:00).

Nine early restricted-network attempts produced ConnectError cooldowns before the permitted-network run. These are environment failures, not proven MET failures. The permitted run honored their cooldowns. Six other districts had prior cooldowns without diagnostic metadata, including Feni and Khagrachhari. Eight permitted requests hit transport timeouts. This audit cannot establish why the older failures occurred. No payload or location validation failure was observed among the 41 available results.

Reference coordinates retain the existing community/DC-office or separately registered city provenance; this checks registry-to-request/response matching, not an independent geographic survey. Feni: 23.0232,91.3840; Khagrachhari: 23.1192,91.9846. Neither is replaced by another district.

| District / ID | Reference lat, lon | Actual status | Acquisition | Error / reason | Earliest next request UTC |
|---|---|---|---|---|---|
| কুমিল্লা / cumilla | 23.4682, 91.1788 | unavailable | existing_cache_or_cooldown | prior cooldown; original reason unrecorded | 2026-11-16T17:55:05.572767+00:00 |
| ফেনী / feni | 23.0232, 91.384 | unavailable | existing_cache_or_cooldown | prior cooldown; original reason unrecorded | 2026-11-16T17:49:56.850750+00:00 |
| ব্রাহ্মণবাড়িয়া / brahmanbaria | 23.957, 91.1119 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:09:44.097646+00:00 |
| রাঙ্গামাটি / rangamati | 22.6556, 92.1754 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:09:53.147393+00:00 |
| নোয়াখালী / noakhali | 22.8695, 91.0993 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:10:02.173463+00:00 |
| চাঁদপুর / chandpur | 23.2332, 90.6712 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:10:11.203053+00:00 |
| লক্ষ্মীপুর / lakshmipur | 22.9424, 90.8411 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:10:20.230274+00:00 |
| চট্টগ্রাম / chattogram | 22.3351, 91.834 | unavailable | existing_cache_or_cooldown | prior cooldown; original reason unrecorded | 2026-11-16T17:32:57.206242+00:00 |
| কক্সবাজার / cox-s-bazar | 21.4431, 91.9738 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:10:30.265115+00:00 |
| খাগড়াছড়ি / khagrachhari | 23.1192, 91.9846 | unavailable | existing_cache_or_cooldown | prior cooldown; original reason unrecorded | 2026-11-16T17:55:44.800614+00:00 |
| বান্দরবান / bandarban | 22.1953, 92.2183 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:10:40.301398+00:00 |
| সিরাজগঞ্জ / sirajganj | 24.4533, 89.7006 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:10:49.326652+00:00 |
| পাবনা / pabna | 23.9985, 89.2336 | unavailable | existing_cache_or_cooldown | ConnectError | 2026-11-16T20:10:58.360528+00:00 |
| বগুড়া / bogura | 24.8465, 89.3777 | unavailable | existing_cache_or_cooldown | prior cooldown; original reason unrecorded | 2026-11-16T20:11:07.392630+00:00 |
| রাজশাহী / rajshahi | 24.374, 88.6011 | available | network_attempt | validated forecast | 2026-11-16T20:11:08.699582+00:00 |
| নাটোর / natore | 24.4205, 89.0002 | available | network_attempt | validated forecast | 2026-11-16T20:11:11.233957+00:00 |
| জয়পুরহাট / joypurhat | 25.0963, 89.04 | unavailable | network_attempt | ConnectTimeout | 2026-11-16T20:11:16.558866+00:00 |
| চাঁপাইনবাবগঞ্জ / chapainababganj | 24.5965, 88.2775 | available | network_attempt | validated forecast | 2026-11-16T20:11:26.909464+00:00 |
| নওগাঁ / naogaon | 24.8325, 88.9248 | available | existing_cache_or_cooldown | validated forecast | 2026-11-16T17:52:41.744363+00:00 |
| যশোর / jashore | 23.1664, 89.2081 | available | network_attempt | validated forecast | 2026-11-16T20:11:35.803590+00:00 |
| সাতক্ষীরা / satkhira | 22.718, 89.0687 | available | network_attempt | validated forecast | 2026-11-16T20:11:39.389860+00:00 |
| মেহেরপুর / meherpur | 23.7622, 88.6318 | available | network_attempt | validated forecast | 2026-11-16T20:11:41.434435+00:00 |
| নড়াইল / narail | 23.1725, 89.5126 | unavailable | network_attempt | ConnectTimeout | 2026-11-16T20:11:49.338960+00:00 |
| চুয়াডাঙ্গা / chuadanga | 23.6401, 88.8418 | available | existing_cache_or_cooldown | validated forecast | 2026-11-16T17:53:26.613412+00:00 |
| কুষ্টিয়া / kushtia | 23.9012, 89.1204 | unavailable | existing_cache_or_cooldown | prior cooldown; original reason unrecorded | 2026-11-16T19:00:52.694007+00:00 |
| মাগুরা / magura | 23.4873, 89.4199 | available | network_attempt | validated forecast | 2026-11-16T20:12:00.388567+00:00 |
| খুলনা / khulna | 22.8157, 89.5686 | available | network_attempt | validated forecast | 2026-11-16T20:12:06.522434+00:00 |
| বাগেরহাট / bagerhat | 22.6515, 89.7859 | available | network_attempt | validated forecast | 2026-11-16T20:12:09.429402+00:00 |
| ঝিনাইদহ / jhenaidah | 23.5448, 89.1539 | available | network_attempt | validated forecast | 2026-11-16T20:12:16.265452+00:00 |
| ঝালকাঠি / jhalokati | 22.6422, 90.2003 | unavailable | network_attempt | TimeoutError | 2026-11-16T20:12:19.942509+00:00 |
| পটুয়াখালী / patuakhali | 22.3596, 90.3298 | available | network_attempt | validated forecast | 2026-11-16T20:12:32.949540+00:00 |
| পিরোজপুর / pirojpur | 22.5781, 89.9983 | available | network_attempt | validated forecast | 2026-11-16T20:12:36.357460+00:00 |
| বরিশাল / barishal | 22.7004, 90.3731 | available | network_attempt | validated forecast | 2026-11-16T20:12:40.117194+00:00 |
| ভোলা / bhola | 22.6859, 90.6481 | available | network_attempt | validated forecast | 2026-11-16T20:12:42.260594+00:00 |
| বরগুনা / barguna | 22.1591, 90.1255 | available | network_attempt | validated forecast | 2026-11-16T20:12:44.220495+00:00 |
| সিলেট / sylhet | 24.8897, 91.8697 | available | network_attempt | validated forecast | 2026-11-16T20:12:52.200152+00:00 |
| মৌলভীবাজার / moulvibazar | 24.4829, 91.7774 | available | network_attempt | validated forecast | 2026-11-16T20:12:55.373670+00:00 |
| হবিগঞ্জ / habiganj | 24.3749, 91.4155 | available | network_attempt | validated forecast | 2026-11-16T20:12:59.574276+00:00 |
| সুনামগঞ্জ / sunamganj | 25.0658, 91.395 | available | network_attempt | validated forecast | 2026-11-16T20:13:06.535535+00:00 |
| নরসিংদী / narsingdi | 23.9322, 90.7154 | available | network_attempt | validated forecast | 2026-11-16T20:13:08.684487+00:00 |
| গাজীপুর / gazipur | 24.0022, 90.4264 | available | network_attempt | validated forecast | 2026-11-16T20:13:19.644453+00:00 |
| শরীয়তপুর / shariatpur | 23.206, 90.3477 | available | network_attempt | validated forecast | 2026-11-16T20:13:27.836531+00:00 |
| নারায়ণগঞ্জ / narayanganj | 23.6336, 90.4964 | available | existing_cache_or_cooldown | validated forecast | 2026-11-16T17:50:14.851690+00:00 |
| টাঙ্গাইল / tangail | 24.2641, 89.918 | available | network_attempt | validated forecast | 2026-11-16T20:13:31.074142+00:00 |
| কিশোরগঞ্জ / kishoreganj | 24.4449, 90.7765 | unavailable | network_attempt | ConnectTimeout | 2026-11-16T20:13:35.105483+00:00 |
| মানিকগঞ্জ / manikganj | 23.8602, 90.0018 | unavailable | network_attempt | ConnectTimeout | 2026-11-16T20:13:44.145524+00:00 |
| ঢাকা / dhaka | 23.7104, 90.4074 | available | existing_cache_or_cooldown | validated forecast | 2026-11-16T20:12:29.185757+00:00 |
| মুন্সিগঞ্জ / munshiganj | 23.5435, 90.5354 | unavailable | network_attempt | ConnectTimeout | 2026-11-16T20:13:54.177463+00:00 |
| রাজবাড়ী / rajbari | 23.7574, 89.6444 | available | existing_cache_or_cooldown | validated forecast | 2026-11-16T17:48:56.001585+00:00 |
| মাদারীপুর / madaripur | 23.1641, 90.1896 | available | network_attempt | validated forecast | 2026-11-16T20:14:04.218191+00:00 |
| গোপালগঞ্জ / gopalganj | 23.005, 89.8266 | available | network_attempt | validated forecast | 2026-11-16T20:14:11.772391+00:00 |
| ফরিদপুর / faridpur | 23.607, 89.8429 | available | network_attempt | validated forecast | 2026-11-16T20:14:15.042456+00:00 |
| পঞ্চগড় / panchagarh | 26.3411, 88.5541 | available | network_attempt | validated forecast | 2026-11-16T20:14:17.089474+00:00 |
| দিনাজপুর / dinajpur | 25.6217, 88.6354 | available | network_attempt | validated forecast | 2026-11-16T20:14:21.921511+00:00 |
| লালমনিরহাট / lalmonirhat | 25.9165, 89.4532 | unavailable | network_attempt | ConnectTimeout | 2026-11-16T20:14:24.152492+00:00 |
| নীলফামারী / nilphamari | 25.9317, 88.856 | available | existing_cache_or_cooldown | validated forecast | 2026-11-16T17:48:32.033605+00:00 |
| গাইবান্ধা / gaibandha | 25.3287, 89.528 | available | network_attempt | validated forecast | 2026-11-16T20:14:34.707632+00:00 |
| ঠাকুরগাঁও / thakurgaon | 26.0336, 88.4616 | available | network_attempt | validated forecast | 2026-11-16T20:14:43.089440+00:00 |
| রংপুর / rangpur | 25.7558, 89.2444 | available | network_attempt | validated forecast | 2026-11-16T20:14:49.958148+00:00 |
| কুড়িগ্রাম / kurigram | 25.8054, 89.6361 | available | existing_cache_or_cooldown | validated forecast | 2026-11-16T17:46:44.241537+00:00 |
| শেরপুর / sherpur | 25.0204, 90.0152 | available | network_attempt | validated forecast | 2026-11-16T20:14:58.160830+00:00 |
| ময়মনসিংহ / mymensingh | 24.7465, 90.4072 | unavailable | network_attempt | ConnectTimeout | 2026-11-16T20:15:08.911549+00:00 |
| জামালপুর / jamalpur | 24.9375, 89.9377 | available | network_attempt | validated forecast | 2026-11-16T20:15:17.950790+00:00 |
| নেত্রকোণা / netrakona | 24.8709, 90.7278 | available | network_attempt | validated forecast | 2026-11-16T20:15:23.110704+00:00 |

## Interpretation and retry

Do not delete private cache files to improve these results. After each recorded cooldown expires, rerun the audit with permitted network access. New transport failures now use a 60-second minimum retry delay, honoring any later provider expiry. This patch does not shorten existing recorded cooldowns. HTTP 403/429 refusals trigger application-wide persisted blocking/backoff. A 403 requires operator investigation; no automatic bypass is implemented.

This audit used the then-current application pipeline before the final transport retry/backoff patch. Final retry behavior is fixture-tested separately; this report remains the original measured result. Run `rtk proxy .venv/bin/python reports/phase91a/verify_weather.py` only with working network access. The script writes this milestone’s JSON; copy it to a dated filename first to retain this run.

Provider references: https://api.met.no/doc/TermsOfService and https://api.met.no/doc/FAQ . Existing human acceptance/contact configuration reused; no contact details are printed. No new paid service or provider permission claim.
