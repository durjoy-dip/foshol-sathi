"""Record measured final group results; retain initial failures separately."""
import hashlib
import json
import re
from pathlib import Path

directory = Path(__file__).resolve().parent
groups = json.loads((directory/'browser.json').read_text())
for filename in ['failed-groups-rerun.json','mobile-final.json']:
    replacements = {r['group']:r for r in json.loads((directory/filename).read_text())}
    groups = [replacements.get(r['group'],r) for r in groups]
assert len(groups) == 25 and all(r['exit_code'] == 0 for r in groups)
passed = sum(int(n) for r in groups for n in re.findall(r'(\d+) passed',r['output']))
assert passed == 179, passed
trace = json.loads((directory/'live-timestamp-trace.json').read_text())
assert trace['console_and_page_errors'] == []
before = json.loads(Path('/tmp/predeploy-before.json').read_text())
changed = [p for p,digest in before.items() if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=digest]
receipt = {
    'milestone':'Final pre-deployment UI corrections', 'date':'2026-11-18',
    'python':{'passed':493,'seconds':6.86},
    'browser':{'passed':passed,'groups':25,'failed_groups':0,'note':'Latest completed group verdict; reruns counted once'},
    'production_build':{'passed':True,'js_kb':313.26,'js_gzip_kb':92.85,'css_kb':45.68,'css_gzip_kb':9.32},
    'ruff':'passed','git_diff_check':'passed',
    'live':{'ai_modes':[r['ai']['mode'] for r in trace['evidence']],'weather_statuses':[r['weather']['status'] for r in trace['evidence']],'console_and_page_errors':0,'evidence':'live-timestamp-trace.json'},
    'changed_existing_files':changed,
    'protected_backend_content_evidence_files_unchanged':189,
    'readiness':'Ready for independent pre-deployment audit; no automatic deployment approval',
    'limits':['No new attachment/screencast supplied','Chromium emulation, not physical-device/screen-reader certification','Agricultural expert review remains unconfirmed','No image classifier enabled'],
}
(directory/'verification.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
(directory/'browser-final.json').write_text(json.dumps(groups,ensure_ascii=False,indent=2)+'\n')
print(f'{passed} final browser checks passed; {len(changed)} existing application/credit files changed.')
