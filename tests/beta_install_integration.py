#!/usr/bin/env python3
"""Opt-in installer smoke in isolated HOME/XDG; uses host/extracted Arch dependency libraries."""
import argparse,json,os,pathlib,subprocess,zipfile
p=argparse.ArgumentParser();p.add_argument('--installer',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--dependency-libs',type=pathlib.Path,help='Build-host fallback with extracted libraries and simulated package queries.');p.add_argument('--offline',action='store_true',help='Skip the optional Steam download and the live account query.');p.add_argument('--active-upgrade',action='store_true',help='Opt-in synthetic desktop renderer handoff, independent of personal state.');a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);home=out/'home';home.mkdir(exist_ok=True);bin_=out/'bin';bin_.mkdir(exist_ok=True)
# Never permit changes to host packages from this test, even with --yes.
(bin_/'sudo').write_text('#!/bin/sh\nexit 99\n');(bin_/'sudo').chmod(0o755)
env=os.environ|{'HOME':str(home),'XDG_CONFIG_HOME':str(home/'config'),'XDG_DATA_HOME':str(home/'data'),'XDG_STATE_HOME':str(home/'state'),'XDG_CACHE_HOME':str(home/'cache'),'PATH':str(bin_)+':'+os.environ['PATH']}
query='exit 0' if a.dependency_libs else 'exec /usr/bin/pacman "$@"'
(bin_/'pacman').write_text('#!/bin/sh\n[ "$1" = "-Q" ] || exit 99\n'+query+'\n');(bin_/'pacman').chmod(0o755)
if a.dependency_libs:env['LD_LIBRARY_PATH']=str(a.dependency_libs.resolve())
else:env.pop('LD_LIBRARY_PATH',None)
optional=['--skip-steam'] if a.offline else []
installer=a.installer.resolve();launcher=home/'.local/bin/wallpaper-studio';results={}
def run(*args):return subprocess.check_output([str(x)for x in args],env=env,text=True,stderr=subprocess.STDOUT,timeout=180)
(out/'install.log').write_text(run('bash',installer,'--yes','--no-launch',*optional))
receipt=home/'data/wallpaper-studio/installation.json';first=json.loads(receipt.read_text());runtime=pathlib.Path(first['runtime']);results['clean_install_cli']=(first['version'] in run(launcher,'--version') and json.loads(run(launcher,'--list'))==[])
with zipfile.ZipFile(installer) as z:
 manifest=json.loads(z.read('manifest.json'))
results['source_commit_matches']=run(launcher,'--build-commit').strip()==manifest['source_commit']
results['carousel_helper_installed']=first.get('fast_events') is True and (runtime/'carousel_event.py').is_file() and 'carousel_event.py' in launcher.read_text()
if a.offline:results['steam_runtime_absent']=not (runtime/'lib/libsteam_api.so').exists()
else:results['workshop_runtime_hash_verified']=(runtime/'lib/libsteam_api.so').exists()
prefs=home/'config/wallpaper-studio/settings.json';prefs.parent.mkdir(parents=True,exist_ok=True);prefs.write_text(json.dumps({'ui_design':3,'theme_scoped_v3':True,'ui_theme':17,'muted':True,'beta_sentinel':'keep'}));before=prefs.read_bytes()
old_renderer=None;personal_before=None
if a.active_upgrade:
 from PIL import Image
 real_launcher=pathlib.Path.home()/'.local/bin/wallpaper-studio'
 if not real_launcher.exists():real_launcher=real_launcher.with_name('wallpaper-lab')
 if real_launcher.exists():personal_before=subprocess.check_output([str(real_launcher),'--status'],text=True)
 image=out/'synthetic.png';Image.new('RGB',(640,360),(23,47,81)).save(image)
 imported=json.loads(run(launcher,'--import',image));rows=json.loads(run(launcher,'--list'));item=next(i for i in rows if i['path']==imported[0])
 settings=json.loads(prefs.read_text());settings.update({'mode':'single','screen':0,'fps':30,'transition_type':0});prefs.write_text(json.dumps(settings))
 run(launcher,'--apply',item['id']);old_renderer=json.loads(run(launcher,'--status'));assert old_renderer['alive'];before=prefs.read_bytes()
stale=None
try:
 if not a.dependency_libs:
  # Simulate a previous private build whose loader fails after a host update.
  assert runtime.resolve().parent==home/'data/wallpaper-studio/releases'
  with (runtime/'lib/libmpv.so.2').open('xb') as f:
   stale=pathlib.Path(f.name);f.write(b'incompatible private library')
  broken=subprocess.run([launcher,'--status'],env=env,capture_output=True,timeout=10)
  assert broken.returncode and b'libmpv.so.2' in broken.stderr
 (out/'upgrade.log').write_text(run('bash',installer,'--yes','--no-launch',*optional))
 if stale:
  results['upgrade_from_broken_private_mpv']=stale.read_bytes()==b'incompatible private library'
 if old_renderer:
  import time
  fresh=json.loads(run(launcher,'--status'));assert fresh['alive'] and fresh['path']==old_renderer['path'] and fresh['pid']!=old_renderer['pid']
  end=time.monotonic()+10
  while pathlib.Path('/proc',str(old_renderer['pid'])).exists() and time.monotonic()<end:time.sleep(.1)
  assert not pathlib.Path('/proc',str(old_renderer['pid'])).exists();results['actual_active_renderer_handoff']=True
  launcher_before=launcher.read_bytes();menu=home/'data/applications/wallpaper-studio.desktop';menu_before=menu.read_bytes();receipt_before=receipt.read_bytes();good_settings=prefs.read_bytes()
  bad=json.loads(good_settings);bad['path']='/missing-beta-fixture';bad['monitor_wallpapers']={k:'/missing-beta-fixture' for k in bad.get('monitor_wallpapers',{})};prefs.write_text(json.dumps(bad));bad_before=prefs.read_bytes()
  failed=subprocess.run(['bash',str(installer),'--yes','--no-launch','--skip-steam'],env=env,text=True,capture_output=True,timeout=180);(out/'failed-upgrade.log').write_text(failed.stdout+failed.stderr)
  assert failed.returncode and launcher.read_bytes()==launcher_before and menu.read_bytes()==menu_before and receipt.read_bytes()==receipt_before and prefs.read_bytes()==bad_before
  assert json.loads(run(launcher,'--status'))['pid']==fresh['pid'] and pathlib.Path('/proc',str(fresh['pid'])).exists();results['actual_failed_upgrade_rollback']=True;prefs.write_bytes(good_settings)
finally:
 if stale:stale.unlink(missing_ok=True)
 if old_renderer:
  run(launcher,'--stop')
  if personal_before is not None:assert subprocess.check_output([str(real_launcher),'--status'],text=True)==personal_before

second=json.loads(receipt.read_text());results['upgrade_keeps_preferences_and_backup']=prefs.read_bytes()==before and first['runtime']!=second['runtime'] and runtime.exists() and (pathlib.Path(second['backup'])/'launcher').exists()
(out/'check.log').write_text(run('bash',installer,'--check'));results['check_mode']=True
runtime=pathlib.Path(second['runtime']);linked=run('ldd',runtime/'wallpaper-studio');(out/'ldd.log').write_text(linked)
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from runtime_payload import check_elf_paths
check_elf_paths(runtime)
results['runtime_no_build_rpath']=True
if not a.dependency_libs:
 results['system_media_libraries']=all(f'{name} => /usr/lib/' in linked for name in ('libmpv.so.2','libglfw.so.3')) and 'not found' not in linked
if not a.offline:
 results['actual_steam_query']=False
 # Steam IPC needs the actual user's home. Keep all app XDG directories isolated.
 steam_env=env|{'HOME':os.environ['HOME']}
 reply=subprocess.run([str(launcher),'--workshop-search','{"text":"landscape","tags":[],"any":false}'],env=steam_env,text=True,capture_output=True,timeout=60,check=True);query=reply.stdout;(out/'steam-stderr.log').write_text(reply.stderr)
 (out/'workshop.log').write_text(query);j=json.loads(query);assert not j.get('error'),j.get('error');results['actual_steam_query']=True
(out/'runtime-path.txt').write_text(str(runtime))
results['uninstall_keeps_user_data']=False
# Keep the runtime for the separate graphical tests; uninstall launcher/menu only.
(out/'uninstall.log').write_text(run('bash',installer,'--uninstall','--yes'));results['uninstall_keeps_user_data']=not launcher.exists() and prefs.read_bytes()==before and runtime.exists()
(out/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2));assert all(results.values())
