"""Losing the graphical session must fail cleanly before any GL calls."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

app = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='wallpaper-studio-display-') as tmp:
    root = Path(tmp)
    env = {k: v for k, v in os.environ.items() if not k.startswith('WALLPAPER_STUDIO_') and k not in
           ('DISPLAY', 'WAYLAND_DISPLAY', 'WAYLAND_SOCKET', 'XAUTHORITY', 'HYPRLAND_INSTANCE_SIGNATURE',
            'SWAYSOCK', 'DBUS_SESSION_BUS_ADDRESS')}
    if '--no-glx' in sys.argv:
        # Only used by CI under a dedicated Xvfb server without GLX.
        env['DISPLAY'] = os.environ['DISPLAY']
        if 'XAUTHORITY' in os.environ:
            env['XAUTHORITY'] = os.environ['XAUTHORITY']
    env.update({f'XDG_{key}_HOME': str(root / key.lower()) for key in ('CONFIG', 'STATE', 'DATA', 'CACHE')})
    env.update(HOME=tmp, XDG_RUNTIME_DIR=tmp, WALLPAPER_STUDIO_LIBRARY=str(root / 'library'),
               WALLPAPER_STUDIO_UI_READ_ONLY='1')
    project = root / 'library/1000'
    project.mkdir(parents=True)
    (project / 'project.json').write_text(json.dumps(dict(type='web', file='index.html', title='Fixture')))
    (project / 'index.html').write_text('<p>Fixture</p>')
    config = root / 'config/wallpaper-studio'
    config.mkdir(parents=True)
    (config / 'carousel.json').write_text(json.dumps([str(project)]))
    for args in (['--switcher-preview'], [], ['--carousel-event', 'offline', '1', '1', 'step']):
        result = subprocess.run([app, *args], env=env, text=True, capture_output=True, timeout=15)
        assert result.returncode == 1 and 'Cannot open a graphical window' in result.stderr, (
            args, result.returncode, result.stdout[-300:], result.stderr[-300:])
    state = root / 'state/wallpaper-studio'
    assert json.loads((state / 'popup/event.json').read_text())['done']
    assert not (state / 'running.json').exists()
    assert json.loads((config / 'carousel.json').read_text()) == [str(project)]
