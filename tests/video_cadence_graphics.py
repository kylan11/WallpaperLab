#!/usr/bin/env python3
"""Check EGL submissions in a disposable, single-output headless Sway session.

This opt-in test changes HEADLESS-1 and adds a second virtual output.
Pass the path to the wallpaper-studio executable as the only argument.
"""

from collections import Counter
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import time

from renderer_readiness_media import child


def submissions(log):
    return Counter(re.findall(rb'wl_surface[#@](\d+)\.attach\(wl_buffer', log.read_bytes()))


def wait_for(path, proc, seconds):
    deadline = time.monotonic() + seconds
    while not path.exists() or not path.stat().st_size:
        assert proc.poll() is None and time.monotonic() < deadline, path
        time.sleep(.01)


def sway(command):
    subprocess.run(['swaymsg', '-q', command], check=True)


def snapshot(project, output, proc):
    request = project / 'transition-request.json'
    request.write_text(json.dumps({'path': str(project), 'token': 'ab12', 'output': output}))
    capture = project / f'snapshot-ab12-{output}.bin'
    wait_for(capture, proc, .8)
    request.unlink()
    pixels = capture.read_bytes()
    magic, pid, w, h, _ = struct.unpack('=5I', pixels[:20])
    assert magic == 0x574C4631 and pid == proc.pid and w * h > 0 and len(pixels) == 20 + w * h * 3
    return w, h


def run(app, project, fps, outputs):
    name = ','.join(outputs)
    log = project / (name + '.log')
    ready = project / (name + '.ready')
    trace = project / 'transition.log'
    cmd = [app, '--render', '--ready-file', ready, '--assets-dir', project, '--fps', '60',
           '--no-fullscreen-pause', '--no-audio-processing', '--volume', '0',
           '--studio-project', project, '--studio-feed-dir', project]
    env = dict(os.environ, SDL_AUDIODRIVER='dummy', WAYLAND_DEBUG='client')
    if name == 'default':
        cmd += ['--window', '0x0x320x180', project]
    elif len(outputs) == 1:
        cmd += ['--screen-root', name, '--bg', project]
    else:
        old = project / 'old.bin'
        old.write_bytes(struct.pack('=5I', 0x574C4631, 0, 1, 1, 0) + bytes((0, 255, 0)))
        transition = {output: {'effect': 1, 'duration': .7, 'file': str(old)} for output in outputs}
        cmd += ['--studio-transition', json.dumps(transition), '--screen-span', name, '--bg', project]
        env['WALLPAPER_STUDIO_TRANSITION_TRACE'] = str(trace)
    with child(cmd, env, log) as proc:
        wait_for(ready, proc, 10)
        assert ready.read_text().strip() == str(proc.pid)
        if len(outputs) > 1:
            time.sleep(1.3)
            samples = [json.loads(line) for line in trace.read_text().splitlines() if line.startswith('{')]
            final = {s['output']: s['frames'] for s in samples if s['progress'] == 1}
            assert set(final) == set(outputs) and min(final.values()) > fps, final
            print('Transition frame counts', final, flush=True)
        else:
            time.sleep(.7)
        start = time.monotonic()
        before = submissions(log)
        time.sleep(2.5)
        delta = submissions(log) - before
        seconds = time.monotonic() - start
        rates = [round(count / seconds, 2) for count in delta.values()]
        print(f'{name} {fps} fps source, {rates} EGL buffers/s per surface', flush=True)
        if len(outputs) > 1:
            sway('output HEADLESS-1 mode --custom 720x400@60Hz')
            time.sleep(.4)
            assert snapshot(project, outputs[0], proc) == (720, 400)
            assert snapshot(project, outputs[1], proc) == (640, 360)
        else:
            # Request a fresh capture while a slow movie can be between frames.
            snapshot(project, name, proc)
        assert proc.poll() is None
        return len(rates) == len(outputs) and all(abs(rate - fps) <= max(1, fps * .2) for rate in rates)


def main():
    app = Path(sys.argv[1]).resolve(strict=True)
    if os.environ.get('WLR_BACKENDS') != 'headless' or not os.environ.get('SWAYSOCK'):
        raise SystemExit('Run only inside a disposable headless Sway session')
    outputs = json.loads(subprocess.check_output(['swaymsg', '-t', 'get_outputs', '-r']))
    if [o['name'] for o in outputs] != ['HEADLESS-1']:
        raise SystemExit('Expected a single disposable HEADLESS-1 output')
    sway('output HEADLESS-1 mode --custom 640x360@144Hz pos 0 0')
    with tempfile.TemporaryDirectory(dir=os.environ['XDG_RUNTIME_DIR']) as tmp:
        results = []
        for fps in (24, 1, 8):
            project = Path(tmp, str(fps))
            project.mkdir()
            (project / 'project.json').write_text(json.dumps({
                'title': 'Cadence fixture', 'type': 'video', 'file': 'clip.mp4',
            }))
            size = '640x180' if fps == 8 else '320x180'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'testsrc2=s={size}:r={fps}',
                            '-t', '8', '-threads', '1', project / 'clip.mp4'], check=True)
            if fps == 8:
                sway('create_output')
                sway('output HEADLESS-2 mode --custom 640x360@60Hz pos 640 0')
                results.append(run(app, project, fps, ['HEADLESS-1', 'HEADLESS-2']))
            else:
                for output in ('default', 'HEADLESS-1'):
                    results.append(run(app, project, fps, [output]))
        assert all(results), 'EGL submission rate failed to follow playback'


if __name__ == '__main__':
    main()
