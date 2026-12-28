#!/usr/bin/env python3
"""Exercise the installed launcher's hot path with an isolated popup host."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[1]
installer = runpy.run_path(repo / 'scripts/beta-install.py')
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    env = dict(os.environ, XDG_STATE_HOME=tmp)
    popup = root / 'wallpaper-studio/popup'
    popup.mkdir(parents=True)
    state = popup / 'event.json'
    state.write_text(json.dumps(dict(epoch='abc', session=4, steps=1, commit=False, done=False)))
    runtime = root / 'runtime with spaces'
    runtime.mkdir()
    stub = runtime / 'wallpaper-studio'
    stub.write_text('#!/bin/sh\nexit 42\n')
    stub.chmod(0o755)
    helper = repo / 'assets/carousel_event.py'
    if helper.exists():
        (runtime / helper.name).write_bytes(helper.read_bytes())
    launcher = root / 'launcher'
    installer['atomic'](launcher, installer['launcher_text'](runtime, fast_events=True), 0o755)

    def send(step, action='step', session=4, epoch='abc'):
        return subprocess.run([launcher, '--carousel-event', epoch, str(session), str(step), action],
                              env=env, timeout=3).returncode

    assert send(1) == 42 and send(2) == 42
    with (popup / 'instance.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert send(3) == 0 and send(2, 'commit') == 0 and send(4) == 0
        assert json.loads(state.read_text()) == dict(epoch='abc', session=4, steps=4, commit=True, done=False)
        assert state.stat().st_mode & 0o777 == 0o600
        for args in [(2, 'step', 5), (2, 'step', 4, 'different'), (0,), (1000001,), (2, 'bad')]:
            assert send(*args) == 42
        assert json.loads(state.read_text()) == dict(epoch='abc', session=4, steps=4, commit=True, done=False)
        state.write_text('{}')
        assert send(2) == 42
    print('Carousel delivery, fallback, ordering and release verified')
