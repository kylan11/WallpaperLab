"""Offline Steam UGC filtering at the real CLI boundary."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

app, steam = map(Path, sys.argv[1:])
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    config = root/'config/wallpaper-studio/settings.json'
    config.parent.mkdir(parents=True)
    calls = root/'calls'
    env = os.environ | dict(HOME=tmp, WALLPAPER_STUDIO_STEAM_API=str(steam.resolve()),
                            STUDIO_TEST_CALLS=str(calls))
    env.update({f'XDG_{key}_HOME': str(root/key.lower()) for key in ('CONFIG','DATA','CACHE','STATE')})

    def run(*args):
        calls.write_text('')
        return subprocess.run([app, *args], env=env, capture_output=True, text=True, timeout=10)

    def search(**kwargs):
        result = run('--workshop-search', json.dumps(kwargs))
        assert not result.returncode, (result.stderr, result.stdout[:300])
        return [item['id'] for item in json.loads(result.stdout)['items']]

    assert search() == ['10000000'], calls.read_text()
    trace = calls.read_text().splitlines()
    assert [s for s in trace if s.startswith('preview')] == ['preview 0']
    assert {'exclude Mature','exclude Questionable','exclude Sensitive'} <= set(trace)
    assert search(mature=True, tags=['Mature'], any=True) == ['10000000']
    assert search(author='76561198000000000') == ['10000000']
    assert not search(text='https://steamcommunity.com/sharedfiles/filedetails/?id=10000001')
    assert not search(text='10000007')
    assert not calls.read_text().count('preview')
    assert run('--workshop-download','10000002').returncode and 'subscribe' not in calls.read_text()
    env['STUDIO_TEST_DEPENDENCY'] = '1'
    assert run('--workshop-download','10000000').returncode
    assert 'dependency restricted' in calls.read_text() and 'subscribe' not in calls.read_text()
    del env['STUDIO_TEST_DEPENDENCY']
    assert run('--ui-option','workshop_mature','1').returncode
    for invalid in (1, 'true', None, False):
        config.write_text(json.dumps({'workshop_mature':invalid}))
        assert not search(text='10000002', mature=True)
    config.write_text(json.dumps({'workshop_mature':True}))
    assert len(search()) == 10 and 'exclude ' not in calls.read_text()
    rows = json.loads(run('--workshop-search','{}').stdout)['items']
    for i in (1,2,3,4,5,6,7,9):
        labels = rows[i]['display_tags']
        assert labels.count('Mature') == 1 and 'Everyone' not in labels
    assert rows[1]['tags'] == ['Scene','Questionable']
    assert search(text='10000001') == ['10000001']
    assert search(text='10000002') == ['10000002']
    assert run('--workshop-download','10000002').returncode and 'subscribe attempted' in calls.read_text()
    config.write_text('{}')
    assert search() == ['10000000']
