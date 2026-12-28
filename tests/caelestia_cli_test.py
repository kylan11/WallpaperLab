#!/usr/bin/env python3
"""Compare real CLI wallpaper generation and the app adapter in isolated XDGs."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

if not shutil.which('caelestia'):
    print('Installed Caelestia CLI is required for palette parity checks')
    sys.exit(77)
from PIL import Image, ImageDraw

helper = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]/'assets/caelestia_cli.py'
targets = ('Terminal', 'Hypr', 'Discord', 'Spicetify', 'Pandora', 'Fuzzel',
           'Btop', 'Nvtop', 'Htop', 'Gtk', 'Qt', 'Warp', 'Chromium', 'Zed', 'Cava')


def isolated_env(home):
    runtime = home/'runtime'
    runtime.mkdir(mode=0o700, parents=True)
    return dict(PATH=os.environ['PATH'], HOME=str(home), XDG_RUNTIME_DIR=str(runtime),
                DBUS_SESSION_BUS_ADDRESS='unix:path='+str(runtime/'no-bus'),
                QT_QPA_PLATFORM='offscreen',
                **{f'XDG_{kind}_HOME': str(home/kind.lower())
                   for kind in ('CONFIG', 'STATE', 'CACHE', 'DATA')})


def run(command, env):
    result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, (command, result.stdout, result.stderr)
    return result.stdout


def generate(home, image, native, hard, adapter):
    env = isolated_env(home)
    config = home/'config/caelestia'/('config.json' if native else 'cli.json')
    config.parent.mkdir(parents=True)
    theme_hook = 'echo theme-applied; printf x >> '+shlex.quote(str(home/'theme-hook'))
    if native:
        settings = {'theme': {'targets': dict.fromkeys(map(str.lower, targets), False),
                              'postHook': theme_hook},
                    'scheme': {'smart': {'mode': not hard, 'flavour': not hard}}}
        baseline = {'name': 'dynamic-hard' if hard else 'dynamic', 'flavour': 'fidelity'}
    else:
        flags = {'enable'+key: False for key in ('Term', *targets[1:])}
        settings = {'theme': dict(flags, postHook=theme_hook),
                    'wallpaper': {'postHook': 'printf x >> '+shlex.quote(str(home/'wallpaper-hook'))}}
        baseline = {'name': 'dynamic', 'flavour': 'hard' if hard else 'default', 'variant': 'fidelity'}
    config.write_text(json.dumps(settings))
    original = config.read_bytes()
    state = home/'state/caelestia'
    state.mkdir(parents=True)
    scheme_file = state/'scheme.json'
    scheme_file.write_text(json.dumps(dict(baseline, mode='dark', colours={})))
    command = [sys.executable, str(helper)] if adapter else ['caelestia', 'wallpaper', 'set' if native else '-f']
    output = run([*command, str(image)], env)
    scheme = json.loads(scheme_file.read_text())
    assert scheme['name'] == baseline['name'] and scheme['colours']['primary']
    if not native or hard:
        assert scheme['flavour'] == baseline['flavour']
    if adapter:
        assert json.loads(output) == scheme
        log = home/'state/wallpaper-studio/integrations/caelestia-cli.log'
        assert log.exists()
        if native:
            assert 'theme-applied' in log.read_text()
            # A failed command must never hand the previous palette to the app.
            failed = subprocess.run([*command, str(home/'missing.jpg')], env=env,
                                    capture_output=True, timeout=30)
            assert failed.returncode != 0 and not failed.stdout
            assert json.loads(scheme_file.read_text()) == scheme
    assert config.read_bytes() == original, 'CLI config changed'
    assert (home/'theme-hook').read_text() == 'x', 'Expected one theme hook'
    if native or adapter:
        assert not (home/'wallpaper-hook').exists(), 'Unexpected wallpaper hook'
    else:
        assert (home/'wallpaper-hook').read_text() == 'x'
    if native:
        assert (state/'wallpaper/path.txt').read_text().strip() == str(image)
    else:
        assert (state/'wallpaper/current').resolve() == image
    return scheme


with tempfile.TemporaryDirectory(prefix='wallpaper-studio-cli-palette-') as tmp:
    root = Path(tmp)
    help_text = run(['caelestia', 'wallpaper', '--help'], isolated_env(root/'probe'))
    native = any(line.split()[:1] == ['set'] for line in help_text.splitlines())
    for hard, color in ((False, '#913bbb'), (True, '#a1e1c3')):
        image = root/f'image {int(hard)}.png'
        im = Image.new('RGB', (640, 360), color)
        ImageDraw.Draw(im).rectangle((30, 20, 280, 320), fill='#d5a354')
        im.save(image)
        expected = generate(root/image.stem/'direct', image, native, hard, False)
        actual = generate(root/image.stem/'adapter', image, native, hard, True)
        assert actual == expected, (image, 'CLI and app adapter generated different schemes')
print('Caelestia CLI palette parity, wallpaper state, theme hooks and config preservation passed')
