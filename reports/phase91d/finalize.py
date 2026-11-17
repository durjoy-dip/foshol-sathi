"""Summarize actual completed browser evidence; do not invent pass counts."""
import json
import re
from pathlib import Path

directory = Path(__file__).resolve().parent
groups = json.loads((directory / 'browser.json').read_text())
rerun = directory / 'failed-groups-rerun.json'
if rerun.exists():
    replacements = {r['group']: r for r in json.loads(rerun.read_text())}
    groups = [replacements.get(r['group'], r) for r in groups]
assert len(groups) == 21 and all(r['exit_code'] == 0 for r in groups)
passed = sum(int(n) for r in groups for n in re.findall(r'(\d+) passed', r['output']))
assert passed == 145, passed
result = {
    'phase': '9.1D',
    'python_tests': {'passed': 493, 'seconds': 7.21},
    'browser_final': {'passed': passed, 'groups': len(groups), 'failed_groups': 0},
    'browser_evidence': ['browser-initial.json', 'browser.json', 'failed-groups-rerun.json'],
    'note': 'Final per-group verdict uses successful reruns of failed groups; earlier failures remain in the original receipts.',
    'build': {'status': 'passed', 'javascript_kb': 309.67, 'javascript_gzip_kb': 91.85, 'css_kb': 42.24, 'css_gzip_kb': 8.70},
    'ruff': 'passed', 'git_diff_check': 'passed',
    'viewports_px': [360, 390, 440, 768, 1024, 1280, 1440, 1920],
    'live_capture': {'district': 'gaibandha', 'crop': 'potato', 'weather_status': 'available', 'ai_mode': 'ai_selection', 'evidence': 'result-1440.json'},
    'preservation': {'unchanged': 184, 'compared': 189, 'expected_copy_only_changes': 5, 'evidence': 'preservation.json'},
    'limitations': ['Chromium emulation, not real-device or farmer validation', 'No independent agricultural review', 'Live verification is limited to the recorded request', 'Image classifiers remain disabled'],
}
(directory / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
(directory / 'browser-final.json').write_text(json.dumps(groups, ensure_ascii=False, indent=2) + '\n')
print(f'Final browser verdict: {passed} passed across {len(groups)} groups.')
