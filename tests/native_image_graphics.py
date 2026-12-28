#!/usr/bin/env python3
"""Check imported stills on an isolated, single-output headless Sway session."""

import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw

from renderer_readiness_media import child
from video_cadence_graphics import submissions, wait_for


def snapshot(project, proc, token):
    request = project / 'transition-request.json'
    request.write_text(json.dumps({'token': token, 'output': 'HEADLESS-1', 'path': str(project)}))
    result = project / f'snapshot-{token}-HEADLESS-1.bin'
    wait_for(result, proc, 3)
    request.unlink()
    data = result.read_bytes()
    magic, pid, width, height, _ = struct.unpack('=5I', data[:20])
    assert magic == 0x574c4631 and pid == proc.pid
    image = Image.frombytes('RGB', (width, height), data[20:])
    return [image.getpixel((x * width // 4, y * height // 4))
            for x, y in [(1, 1), (3, 1), (1, 3), (3, 3)]]


def verify(pixels, expected):
    for actual, target in zip(pixels, expected):
        assert max(abs(i - j) for i, j in zip(actual, target)) < 5, (pixels, expected)


def run(app, env, root, ext, scale):
    path = root / ('input.' + ext)
    colors = [(220, 20, 20), (20, 230, 20), (20, 20, 220), (180, 70, 30)]
    image = Image.new('RGBA' if ext == 'png' else 'RGB', (640, 360))
    draw = ImageDraw.Draw(image)
    for i, color in enumerate(colors):
        x, y = i % 2 * 320, i // 2 * 180
        draw.rectangle((x, y, x + 319, y + 179), fill=color + (128,) if ext == 'png' and not i else color)
    image.save(path)
    if ext == 'png':
        colors[0] = (110, 10, 10)  # 50% alpha over the import page's black background

    project = Path(json.loads(subprocess.check_output([app, '--import', path], env=env))[0]).resolve()
    assert project.parent == root / 'data/wallpaper-studio/wallpapers'
    original = {file: file.read_bytes() for file in project.iterdir()}
    ready, profile, log = project / 'ready', project / 'profile.json', root / (ext + '.log')
    cmd = [app, '--render', '--ready-file', ready, '--assets-dir', project, '--fps', '60', '--volume', '0',
           '--no-fullscreen-pause', '--no-audio-processing', '--studio-feed-dir', project, '--studio-project', project,
           '--studio-profile-file', profile, '--screen-root', 'HEADLESS-1', '--scaling', 'fill', '--bg', project]
    if scale != 100:
        cmd.extend(['--studio-scale', str(scale)])
    with child(cmd, env | {'WAYLAND_DEBUG': 'client'}, log) as proc:
        wait_for(ready, proc, 10)
        assert ready.read_text().strip() == str(proc.pid)
        assert all(not file.read_text().strip() for file in Path('/proc', str(proc.pid), 'task').glob('*/children'))
        time.sleep(.4)
        before = submissions(log)
        time.sleep(.7)
        assert before and submissions(log) == before, 'Unchanged image resubmitted to Wayland'
        verify(snapshot(project, proc, 'a'), colors)
        profile.write_text(json.dumps({str(project): {'image': {'flip_x': 1}}}))
        time.sleep(.3)
        verify(snapshot(project, proc, 'b'), [colors[1], colors[0], colors[3], colors[2]])
    assert all(file.read_bytes() == contents for file, contents in original.items())
    print(f'{ext} at {scale}% passed idle, snapshot, transform and import preservation checks', flush=True)


def main():
    app = Path(sys.argv[1]).resolve()
    if os.environ.get('WLR_BACKENDS') != 'headless' or not os.environ.get('SWAYSOCK'):
        raise SystemExit('Run only in a private headless Sway session')
    outputs = json.loads(subprocess.check_output(['swaymsg', '-t', 'get_outputs', '-r']))
    if [o['name'] for o in outputs] != ['HEADLESS-1']:
        raise SystemExit('Expected one headless output')
    with tempfile.TemporaryDirectory(dir=os.environ['XDG_RUNTIME_DIR']) as tmp:
        root = Path(tmp).resolve()
        env = dict(os.environ, HOME=str(root), SDL_AUDIODRIVER='dummy', WALLPAPER_STUDIO_LIBRARY=str(root / 'empty'))
        for key in ('config', 'state', 'data', 'cache'):
            env[f'XDG_{key.upper()}_HOME'] = str(root / key)
        for ext, scale in [('png', 100), ('jpg', 75), ('jpeg', 50)]:
            run(app, env, root, ext, scale)


if __name__ == '__main__':
    main()
