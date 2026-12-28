"""Offline checks for opt-in session restore and reversible resource choices."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

app = Path(sys.argv[1]).resolve()

with tempfile.TemporaryDirectory(prefix='wallpaper-studio-session-') as tmp:
    root = Path(tmp)
    home = root / 'test user'
    config = root / 'config'
    library = root / 'library'
    project = library / 'one'
    project.mkdir(parents=True)
    (project / 'project.json').write_text(json.dumps({
        'type': 'web', 'file': 'index.html', 'lab_origin': 'local',
    }))
    (project / 'index.html').write_text('<body>fixture</body>')
    launcher = home / '.local/bin/wallpaper-studio'
    launcher.parent.mkdir(parents=True)
    fake = root / 'hyprctl'
    fake.write_text("""#!/bin/sh
echo '[{"name":"TEST","width":1600,"height":900,"focused":true}]'
""")
    fake.chmod(0o755)
    env = os.environ | dict(HOME=str(home), PATH=str(root)+':'+os.environ['PATH'],
        XDG_CONFIG_HOME=str(config), XDG_STATE_HOME=str(root / 'state'),
        XDG_CACHE_HOME=str(root / 'cache'), XDG_DATA_HOME=str(root / 'data'),
        WALLPAPER_STUDIO_LIBRARY=str(library))

    def run(*args, ok=True):
        result = subprocess.run([app, *args], env=env, capture_output=True, text=True, timeout=15)
        assert (result.returncode == 0) == ok, (args, result.stderr)
        return result.stdout

    def toggle(action):
        return json.loads(run('--autostart', action))['enabled']

    entry = config / 'autostart/wallpaper-studio.desktop'
    hook = config / 'systemd/user/hyprland-session.target.d/50-wallpaper-studio.conf'
    assert not toggle('repair') and not hook.exists()
    assert not toggle('status')
    run('--session-start')
    run('--autostart', 'on', ok=False)
    assert not entry.exists()
    launcher.symlink_to(app)
    assert toggle('on') and toggle('status')
    assert r'Wants=app-wallpaper\x2dstudio@autostart.service' in hook.read_text()
    original = entry.read_bytes()
    assert f'Exec="{launcher}" --session-start\n' in original.decode()
    assert toggle('on') and entry.read_bytes() == original
    if shutil.which('desktop-file-validate'):
        subprocess.run(['desktop-file-validate', entry], check=True, env=env)
    run('--session-start')  # Empty profile must not open a window or start a renderer.
    assert not (root / 'state/wallpaper-studio/running.json').exists()
    assert not toggle('off') and not entry.exists() and not hook.exists()
    assert not toggle('off')
    backups = list((root / 'state/wallpaper-studio/backups').rglob(entry.name))
    assert len(backups) == 1 and backups[0].read_bytes() == original
    entry.write_bytes(original)
    assert toggle('repair') and hook.exists() and entry.read_bytes()==original
    managed=hook.read_bytes()
    hook.write_text('custom')
    run('--autostart','off',ok=False)
    assert hook.read_text()=='custom' and entry.read_bytes()==original
    hook.write_bytes(managed)
    assert not toggle('off')
    legacy = ('[Desktop Entry]\nType=Application\nName=Wallpaper Studio background\n'
              f'Exec="{launcher}" --restore\nTerminal=false\nX-GNOME-Autostart-enabled=true\n')
    for action in ['repair', 'on']:
        entry.write_text(legacy)
        assert toggle(action) and entry.read_bytes() == original and hook.read_bytes() == managed
        assert any(p.read_text() == legacy for p in (root/'state/wallpaper-studio/backups').rglob(entry.name))
        assert not toggle('off')
    for changed in [legacy+'Hidden=true\n', legacy.replace('true','false'),
                    legacy.replace('--restore','--restore --extra'),legacy.replace(str(launcher),'/other')]:
        entry.write_text(changed)
        assert not toggle('repair') and not hook.exists()
        run('--autostart','on',ok=False)
        assert entry.read_text() == changed and not hook.exists()
    entry.write_text(legacy)
    hook.write_text('custom')
    run('--autostart','repair',ok=False)
    assert entry.read_text()==legacy and hook.read_text()=='custom'
    hook.unlink()
    entry.write_text('user-managed')
    assert not toggle('repair') and not hook.exists()
    for action in ['on', 'off']:
        run('--autostart', action, ok=False)
        assert entry.read_text() == 'user-managed'
    entry.unlink()
    entry.symlink_to(backups[0])
    run('--autostart', 'on', ok=False)
    assert entry.is_symlink() and backups[0].read_bytes() == original
    entry.unlink()
    old_launcher = launcher.with_name('wallpaper-lab')
    old_entry = entry.with_name('wallpaper-lab.desktop')
    old_hook = hook.with_name('50-wallpaper-lab.conf')
    old_bytes = original.replace(b'Wallpaper Studio', b'Wallpaper Lab').replace(
        b'bin/wallpaper-studio', b'bin/wallpaper-lab').replace(b'Wallpaper-Studio', b'Wallpaper-Lab')
    old_hook_bytes = managed.replace(b'Wallpaper Studio', b'Wallpaper Lab').replace(
        b'x2dstudio', b'x2dlab')
    old_entry.write_bytes(old_bytes)
    old_hook.write_bytes(old_hook_bytes)
    assert not toggle('repair') and not entry.exists()  # No installer alias.
    old_launcher.symlink_to(launcher)
    old_entry.write_bytes(old_bytes + b'Hidden=true\n')
    assert not toggle('repair') and not entry.exists()
    old_entry.write_bytes(old_bytes)
    assert toggle('status') and not entry.exists()
    old_hook.write_text('custom')
    run('--autostart', 'repair', ok=False)
    assert old_entry.read_bytes() == old_bytes and not entry.exists() and not hook.exists()
    old_hook.write_bytes(old_hook_bytes)
    assert toggle('repair') and entry.read_bytes() == original and hook.read_bytes() == managed
    assert not old_entry.exists() and not old_hook.exists()
    for path, data in [(old_entry,old_bytes), (old_hook,old_hook_bytes)]:
        assert any(p.read_bytes() == data for p in (root/'state/wallpaper-studio/backups').rglob(path.name))
    assert not toggle('off')
    old_entry.write_bytes(old_bytes)
    assert not toggle('off') and not old_entry.exists() and not hook.exists()
    prefs = config / 'wallpaper-studio/settings.json'
    prefs.parent.mkdir(exist_ok=True, parents=True)
    first = json.loads(run('--ui-preferences'))['settings']
    assert first['library_view']==0 and first['disable_audio_processing']
    assert not first['media_metadata'] and not first['web_network']
    assert '--studio-web-network' not in json.loads(run('--plan','one'))
    run('--ui-option','web_network','1')
    run('--ui-option','media_metadata','1')
    web_plan=json.loads(run('--plan','one'))
    assert '--studio-web-network' in web_plan and '--studio-media-metadata' not in web_plan
    for view in (1,2,3,0):
        run('--ui-option','library_view',str(view))
        assert json.loads(prefs.read_text())['library_view']==view
    assert prefs.stat().st_mode & 0o777 == 0o600
    prefs.write_text(json.dumps(dict(fps=90, muted=False, disable_mouse=False,
        disable_parallax=False, disable_particles=False, disable_audio_processing=False)))

    def plan():
        return json.loads(run('--plan', 'one'))

    before = plan()
    assert '--studio-lightweight' not in before and '--studio-scale' not in before
    for key in ['simple_ui', 'lightweight']:
        run('--ui-option', key, '1')
    for scale in [50, 75]:
        run('--ui-option', 'render_scale', str(scale))
        args = plan()
        assert args[args.index('--studio-scale') + 1] == str(scale)
        assert args[args.index('--fps') + 1] == '30'
        assert args[args.index('--volume') + 1] == '100'
        assert {'--studio-lightweight', '--no-audio-processing', '--disable-mouse',
                '--disable-parallax', '--disable-particles'}.issubset(args)
    run('--ui-option', 'render_scale', '0', ok=False)
    assert json.loads(prefs.read_text())['render_scale'] == 75
    run('--ui-option', 'render_scale', '100')
    run('--ui-option', 'lightweight', '0')
    assert plan() == before  # Simple UI alone must not alter rendering.
    run('--ui-option', 'lightweight', '1')
    for target in [5, 10, 15]:
        run('--ui-option', 'fps', str(target))
        args = plan()
        assert args[args.index('--fps') + 1] == str(target)
    def resolution():
        args = plan()
        return args[args.index('--studio-resolution')+1]

    assert resolution() == '1600x900'
    run('--render-resolution', '1280x720')
    assert resolution() == '1280x720'
    run('--render-resolution', '1024x768', 'one')
    assert resolution() == '1024x768'
    run('--render-resolution', '8000x0', 'one', ok=False)
    assert resolution() == '1024x768'
    run('--render-resolution', 'default', 'one')
    assert resolution() == '1280x720'
    run('--render-resolution', 'original')
    assert resolution() == 'original'
    run('--render-resolution', 'auto')
    assert resolution() == '1600x900'

    workshop = library / '1234'
    workshop.mkdir()
    manifest = workshop / 'project.json'
    manifest.write_text(json.dumps({'type': 'video', 'file': 'clip.mp4'}))
    run('--plan', '1234', ok=False)
    (workshop / 'clip.mp4').touch()
    video = json.loads(run('--plan', '1234'))
    assert video[video.index('--bg')+1] == str(workshop)
    assert Path(video[video.index('--assets-dir')+1]) == root / 'state/wallpaper-studio/local-assets'
    preset = library / '1235'
    preset.mkdir()
    (preset / 'project.json').write_text(json.dumps({'dependency': '1234'}))
    run('--plan', '1235', ok=False)
    for kind, filename in [('web', 'index.html'), ('scene', 'scene.json')]:
        (workshop / filename).write_text('{}')
        manifest.write_text(json.dumps({'type': kind, 'file': filename}))
        run('--plan', '1234', ok=False)
    assets = home / '.local/share/Steam/steamapps/common/wallpaper_engine/assets'
    assets.mkdir(parents=True)
    scene = json.loads(run('--plan', '1234'))
    assert scene[scene.index('--assets-dir')+1] == str(assets)

    assert not (root / 'state/wallpaper-studio/running.json').exists()
    print('Opt-in session and resource settings passed')
