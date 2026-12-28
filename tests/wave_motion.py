#!/usr/bin/env python3
"""Exercise the native Wave popup on private Xvfb with five synthetic covers."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PIL import Image

from renderer_readiness_media import child


COLORS = ['#fa3030', '#28dd62', '#3333ef', '#eacc35', '#29ccdc']


def sample(proc, trace, until):
    frames = []
    stamp = None
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        time.sleep(.002)
        assert proc.poll() is None, ('popup exited', proc.returncode, trace)
        try:
            revision = trace.stat().st_mtime_ns
            if revision == stamp:
                continue
            frame = json.loads(trace.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            continue  # The trace is rewritten in place on every frame.
        stamp = revision
        if frame['hits']:
            frames.append(frame)
            if until(frame):
                return frames
    raise AssertionError(('popup timeout', trace, frames[-1:]))


def distance(frame):
    center = frame['padding'] + frame['width'] / 2
    return min((x + w / 2 - center for index, x, _, w, _ in frame['hits']
                if index == frame['selected']), key=abs, default=float('inf'))


def verify(frames, name):
    for frame in frames:
        assert frame['position'] == (frame['steps'] - 1) % len(COLORS), frame
        left = top = frame['padding']
        right = left + frame['width']
        hits = frame['hits']
        assert len(hits) >= 2, frame
        for _, x, y, w, h in hits:
            assert x >= left - .2 and x + w <= right + .2, ('clickable outside Wave', frame)
            assert y >= top - .2 and y + h <= top + frame['height'] + .2, ('clipped Wave', frame)
        # Repeated favorites at opposite ends are fine. Two copies of the
        # same cover under the focus would leave a ghost while scrolling.
        for n, (i, x, _, w, _) in enumerate(hits):
            for j, other, _, width, _ in hits[:n]:
                if i == j:
                    assert min(x+w, other+width) <= max(x, other)+.2, ('duplicate slot', frame)
    print(f'{name}: {len(frames)} frames, bounded Wave slots', flush=True)


def check_stack(image, frame):
    hits = frame['hits']
    center = image.width // 2
    i, x, y, w, h = hits[-1]
    assert i == frame['selected'], ('selected cover is behind another cover', hits)
    for direction in (-1, 1):
        cx = center + direction * .8 * frame['tile']
        neighbor = min(hits, key=lambda hit: abs(hit[1] + hit[3]/2 - cx))
        assert abs(neighbor[1] + neighbor[3]/2 - cx) < .3, ('detached covers', hits)
        # On both sides the enlarged cover must own the overlap, visually
        # and in the reverse draw order used for mouse input.
        px, py = round(center + direction * frame['tile'] * .5), round(y+h/2)
        assert neighbor[1] < px < neighbor[1]+neighbor[3]
        assert image.getpixel((px, py)) == image.getpixel((center, py)), 'covered selection'
    assert image.getpixel((center, round(y+h+2)))[3] == 0, 'shadow below selection'


def check(app, root):
    config = root / 'config/wallpaper-studio'
    config.mkdir(parents=True)
    env = os.environ.copy()
    env.update({f'XDG_{key}_HOME': str(root / key.lower()) for key in ('CONFIG', 'STATE', 'DATA', 'CACHE')})
    env.update(HOME=str(root), WALLPAPER_STUDIO_LIBRARY=str(root / 'library'), WALLPAPER_STUDIO_UI_READ_ONLY='1')
    # Supply the two focused-output refresh rates independently of the test host.
    hyprctl = root / 'hyprctl'
    hyprctl.write_text("""#!/usr/bin/env python3
import json, os, sys
hz = float(os.environ['STUDIO_TEST_REFRESH'])
print(json.dumps([dict(name='other', width=1920, height=1080, focused=False, refreshRate=60),
                  dict(name='target', width=2560, height=1440, focused=True, refreshRate=hz)]
                 if sys.argv[1] == 'monitors' else []))
""")
    hyprctl.chmod(0o755)
    env['PATH'] = str(root) + os.pathsep + env['PATH']
    paths = []
    for i, color in enumerate(COLORS):
        project = root / 'library' / str(1000 + i)
        project.mkdir(parents=True)
        (project / 'index.html').write_text('<p>Fixture</p>')
        (project / 'project.json').write_text(json.dumps(dict(
            title=f'Cover {i}', type='web', file='index.html', preview='preview.png')))
        Image.new('RGB', (160, 160), color).save(project / 'preview.png')
        paths.append(str(project))
    # A single cover exposes the whole background, including the area
    # where a dark strip or selection shadow used to leak through.
    (config / 'carousel.json').write_text(json.dumps(paths[:1]))
    (config / 'settings.json').write_text(json.dumps(dict(
        carousel_layout=3, switcher_zoom=132, reduce_motion=True)))
    capture = root / 'single'
    capture.mkdir()
    trace = capture / 'trace.json'
    env.update(WALLPAPER_STUDIO_POPUP_STATE=str(trace), WALLPAPER_STUDIO_POPUP_CAPTURE=str(capture),
               WALLPAPER_STUDIO_POPUP_HIDDEN='1', STUDIO_TEST_REFRESH='60')
    shot = capture / 'step-1-2.png'
    with child([app, '--carousel-event', 'single', '1', '1', 'step'], env, capture / 'popup.log') as proc:
        last = sample(proc, trace, lambda f: shot.exists() and shot.read_bytes().endswith(b'IEND\xaeB`\x82'))[-1]
    assert len(last['hits']) == 1
    with Image.open(shot) as im:
        alpha = im.getchannel('A')
        x, y = im.width // 2, im.height // 2
        assert alpha.getpixel((x, y)) == 255, 'missing cover'
        assert alpha.getpixel((last['padding'] + 1, y)) == 0, 'dark strip behind Wave'
        assert alpha.getpixel((x, y + round(last['tile'] * .66) + 1)) == 0, 'shadow below Wave'
    (config / 'carousel.json').write_text(json.dumps(paths))

    for name in ('forward', 'reverse', 'reduced', 'rapid'):
        hz = dict(forward=143.981, reverse=240.002, reduced=240.002, rapid=0)[name]
        env['STUDIO_TEST_REFRESH'] = str(hz)
        capture = root / name
        capture.mkdir()
        trace = capture / 'trace.json'
        env.update(WALLPAPER_STUDIO_POPUP_STATE=str(trace), WALLPAPER_STUDIO_POPUP_CAPTURE=str(capture),
                   WALLPAPER_STUDIO_POPUP_HIDDEN='1')
        settings = dict(theme_scoped_v3=True, ui_design=2, ui_theme=3, switcher_palette=27,
                        carousel_layout=3, switcher_size=100, switcher_zoom=132, switcher_motion=350,
                        switcher_reverse=int(name == 'reverse'), reduce_motion=name == 'reduced',
                        wave_speed=100, wave_height=24)
        (config / 'settings.json').write_text(json.dumps(settings))
        event = [app, '--carousel-event', 'wave-' + name, '1']
        cmd = event + ['5' if name == 'rapid' else '1', 'step']
        with child(cmd, env, capture / 'popup.log') as proc:
            if name == 'rapid':
                # Start on the last card, cross the seam, then retarget while still moving.
                frames = sample(proc, trace, lambda f: f['focus'] > .98)
                for step in (6, 8, 11, 13, 17):
                    subprocess.run(event + [str(step), 'step'], env=env, check=True, timeout=5)
                    frames.extend(sample(proc, trace, lambda f: f['steps'] == step))
                frames.extend(sample(proc, trace, lambda f: f['focus'] > .99 and abs(distance(f)) < 1))
            else:
                # Drive the actual shortcut host. Slow software rendering should
                # not let the preview timer advance before a capture settles.
                def captured(step):
                    path = capture / f'step-{step}-2.png'
                    return path.exists() and path.read_bytes().endswith(b'IEND\xaeB`\x82')
                frames = sample(proc, trace, lambda f: captured(1))
                subprocess.run(event + ['2', 'step'], env=env, check=True, timeout=5)
                frames.extend(sample(proc, trace, lambda f: f['steps'] == 2 and
                                     abs(distance(f)) < 1 and captured(2)))
        (capture / 'frames.json').write_text(json.dumps(frames))
        verify(frames, name)
        expected = dict(forward=144, reverse=240, reduced=60, rapid=120)[name]
        assert max(f['target_fps'] for f in frames) == expected, name
        if name != 'rapid':
            assert any(f['steps'] == 1 and f['target_fps'] == (72 if name == 'forward' else 60)
                       for f in frames), ('no settled cadence', name)
        if name == 'rapid':
            assert frames[-1]['position'] == 1
            continue
        move = [f for f in frames if f['steps'] == 2]
        assert len(move) > 2 and abs(distance(move[-1])) < 1, (name, move[-1:])
        settled = move[-1]
        assert any(i == settled['selected'] and width + 8 > settled['tile'] * 1.3
                   for i, _, _, width, _ in settled['hits']), ('lost zoom', settled)
        if name == 'reduced':
            assert all(f['hits'] == move[-1]['hits'] for f in move), 'reduced motion still drifts'
        else:
            sign = -1 if name == 'reverse' else 1
            offsets = [sign * distance(f) for f in move]
            assert any(.2 < d / settled['tile'] < .8 for d in offsets), ('missing transition', offsets)
            # Idle Wave motion should remain visible without any horizontal navigation.
            heights = {y for f in frames if f['steps'] == 1 for i, _, y, _, _ in f['hits']
                       if i == f['selected']}
            assert len(heights) > 1, 'Wave stopped oscillating'
            assert all(b <= a + .2 for a, b in zip(offsets, offsets[1:])), ('reversed motion', offsets)
        for step in (1, 2):
            with Image.open(capture / f'step-{step}-2.png') as image:
                if name == 'reduced' and step == 2:
                    check_stack(image.convert('RGBA'), settled)
                pixel = image.convert('RGB').getpixel((image.width // 2, image.height // 2))
                expected = bytes.fromhex(COLORS[step - 1][1:])
                assert max(abs(a - b) for a, b in zip(pixel, expected)) < 5, (name, step, pixel)
    assert not (root / 'state/wallpaper-studio/running.json').exists()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, required=True, help='Direct application executable')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=args.output.resolve(), prefix='wave-'))
    env = {k: v for k, v in os.environ.items() if not k.startswith('WALLPAPER_STUDIO_') and k not in
           ('DISPLAY', 'WAYLAND_DISPLAY', 'WAYLAND_SOCKET', 'HYPRLAND_INSTANCE_SIGNATURE', 'SWAYSOCK',
            'XAUTHORITY', 'DBUS_SESSION_BUS_ADDRESS')}
    env.update(XDG_SESSION_TYPE='x11', LIBGL_ALWAYS_SOFTWARE='1', XDG_RUNTIME_DIR=str(root))
    help_text = subprocess.check_output(['xvfb-run', '--help'], text=True, stderr=subprocess.STDOUT)
    display = '--auto-display' if '--auto-display' in help_text else '-a'
    subprocess.run(['xvfb-run', display, '-s', '-screen 0 1600x1000x24', sys.executable, '-B', '-c',
                    'import sys;from pathlib import Path;from wave_motion import check;check(*map(Path,sys.argv[1:]))',
                    args.app.resolve(), root], cwd=Path(__file__).parent, env=env, check=True)
