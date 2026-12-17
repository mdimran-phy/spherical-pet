#!/usr/bin/env python3
"""Repeat the minimal one-event command without an output path or display."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

exe = str(Path(sys.argv[1]).resolve())
env = os.environ.copy()
env.pop('DISPLAY', None)
env.pop('WAYLAND_DISPLAY', None)
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    existing = root / 'results' / 'run'
    existing.mkdir(parents=True)
    sentinel = existing / 'keep.txt'
    sentinel.write_text('previous results')
    # Also skip an existing file rather than treating it as an output directory.
    occupied = root / 'results' / 'run_001'
    occupied.write_text('keep this file')
    for index, extra in [(2, []), (3, ['--config', str(Path(__file__).resolve().parents[1] / 'config/default.conf')])]:
        run = subprocess.run([exe, '-e', '1', *extra], cwd=root, env=env,
                             text=True, capture_output=True, timeout=40)
        assert run.returncode == 0, run.stdout + run.stderr
        relative = f'results/run_{index:03d}'
        output = root / relative
        assert f'Output directory: {relative}' in run.stdout
        assert 'PET_DISPLAY' not in run.stdout
        summary = json.loads((output / 'summary.json').read_text())
        assert summary['events'] == 1 and summary['guard_killed_tracks'] == 0
        resolved = (output / 'resolved.conf').read_text()
        assert f'output = {relative}\n' in resolved and 'batch = 1\n' in resolved
    assert sentinel.read_text() == 'previous results'
    assert occupied.read_text() == 'keep this file'
    for filename in ['events.csv', 'sipm_hits.csv', 'summary.json']:
        assert (root/'results/run_002'/filename).read_bytes() == (root/'results/run_003'/filename).read_bytes()
print('PASS: repeated -e 1, automatic output, existing-file preservation, headless batch fallback, saved resolved settings')
