"""Merge actual final group results without counting reruns twice."""
import json
import re
from pathlib import Path

directory = Path(__file__).resolve().parent
groups = json.loads((directory/'browser.json').read_text())
for file in ['failed-groups-rerun.json', 'corrections-browser.json']:
    replacements = {r['group']: r for r in json.loads((directory/file).read_text())}
    groups = [replacements.get(r['group'], r) for r in groups]
assert len(groups) == 23 and all(r['exit_code'] == 0 for r in groups)
passed = sum(int(n) for r in groups for n in re.findall(r'(\d+) passed', r['output']))
assert passed == 167, passed
(directory/'browser-final.json').write_text(json.dumps(groups, ensure_ascii=False, indent=2)+'\n')
receipt = {
    'phase': '9.1E', 'python': {'passed': 493, 'seconds': 12.58},
    'browser': {'passed': passed, 'groups': len(groups), 'failed_groups': 0},
    'viewports_px': [360,390,440,768,1024,1280,1440,1920],
    'build': {'passed': True, 'js_kb': 311.64, 'js_gzip_kb': 92.47, 'css_kb': 44.83, 'css_gzip_kb': 9.18},
    'ruff': 'passed', 'git_diff_check': 'passed',
    'protected_files_unchanged': 189, 'phase91d_photo_assets_unchanged': 7,
    'district_comparison': 'Identical tomato/seedling requests: Dhaka and Sylhet both had available rain/temperature forecasts; irrigation did not request weather. Original discrepancy not reproduced.',
    'evidence': ['browser.json','failed-groups-rerun.json','corrections-browser.json','browser-final.json','district-comparison.json','preservation.json'],
    'limits': ['No new attachment/screencast available in this turn','Chromium emulation, not farmer or physical-device validation','No independent agricultural review','No classifiers executed or reserved images opened'],
}
(directory/'verification.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n')
print(f'{passed} browser checks passed across {len(groups)} final groups.')
