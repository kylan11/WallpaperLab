#!/usr/bin/env python3
"""Measure CPU time for an idle library with a fixed, synthetic catalog."""

import argparse
import json
import os
from pathlib import Path
import tempfile
import time

from PIL import Image

from renderer_readiness_media import child


def sample(proc):
    stat = Path('/proc', str(proc.pid), 'stat').read_text().rsplit(')', 1)[1].split()
    return time.monotonic(), (int(stat[11]) + int(stat[12])) / os.sysconf('SC_CLK_TCK')


def measure(app, root, simple, seconds, visible):
    config = root / 'config/wallpaper-studio'
    config.mkdir(parents=True, exist_ok=True)
    (config / 'settings.json').write_text(json.dumps({
        'theme_scoped_v3': True, 'language': 'en', 'ui_design': 0, 'ui_theme': 14,
        'page_size': 100, 'simple_ui': simple, 'caelestia_enabled': False,
    }))
    library = root / 'library'
    for i in range(100):
        project = library / str(i + 1000)
        project.mkdir(parents=True)
        (project / 'project.json').write_text(json.dumps({
            'title': f'Gallery {i}', 'type': 'web', 'file': 'index.html', 'preview': 'preview.png',
        }))
        (project / 'index.html').write_text('<body></body>')
        Image.new('RGB', (320, 180), (i, 80, 120)).save(project / 'preview.png')
    env = {k: v for k, v in os.environ.items() if not k.startswith('WALLPAPER_STUDIO_')}
    env.update({f'XDG_{key}_HOME': str(root / key.lower()) for key in ('CONFIG', 'STATE', 'CACHE', 'DATA')})
    env.update(HOME=str(root), WALLPAPER_STUDIO_LIBRARY=str(library), WALLPAPER_STUDIO_UI_HIDDEN='1',
               WALLPAPER_STUDIO_UI_READ_ONLY='1', WALLPAPER_STUDIO_UI_STATE=str(root / 'ui'))
    if visible:
        del env['WALLPAPER_STUDIO_UI_HIDDEN']
    with child([app], env, root / 'selector.log') as proc:
        deadline = time.monotonic() + 15
        while not (root / 'ui').exists():
            assert time.monotonic() < deadline and proc.poll() is None, root / 'selector.log'
            time.sleep(.05)
        time.sleep(5 if visible else 3)
        assert json.loads((root / 'ui').read_text())['results'] == 100
        before = (root / 'ui').stat().st_mtime_ns
        start, ticks = sample(proc)
        rates = []
        for _ in range(seconds):
            time.sleep(1)
            rates.append(json.loads((root / 'ui.style').read_text())['fps'])
        # Unrelated compositor callbacks must not turn a settled window into a busy loop.
        if visible:
            assert max(rates) <= 35, ('unbounded idle redraws', rates)
        end, total = sample(proc)
        assert (root / 'ui').stat().st_mtime_ns > before, 'idle selector stopped servicing timers'
        assert not (root / 'state/wallpaper-studio/running.json').exists()
    return {'simple_ui': simple, 'sampled_fps': rates, 'seconds': round(end-start, 3),
            'cpu_percent_one_core': round(100*(total-ticks)/(end-start), 2)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seconds', type=int, default=5)
    parser.add_argument('--visible', action='store_true', help='Use a private display to test a mapped window')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=args.output.resolve(), prefix='selector-idle-'))
    print('Evidence', root, flush=True)
    results = []
    for simple in (False, True):
        results.append(measure(args.app.resolve(), root / ('simple' if simple else 'normal'), simple, args.seconds, args.visible))
        print(results[-1], flush=True)
    (root / 'results.json').write_text(json.dumps(results, indent=2))
