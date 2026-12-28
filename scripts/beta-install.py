#!/usr/bin/env python3
"""Bootstrap embedded in the beta .run. Installs only allowlisted, verified payload files."""
import argparse, ctypes, fcntl, hashlib, io, json, os, pathlib, platform, re, shlex
import shutil, signal, subprocess, sys, tarfile, tempfile, time, urllib.request, zipfile
from contextlib import ExitStack
P=pathlib.Path
APP='wallpaper-studio'
FORMER='wallpaper-lab'
SYSTEM_LIB=P('/usr/lib')

def sha(data):return hashlib.sha256(data).hexdigest()
def ask(question,yes=False):
 if yes:return True
 if not sys.stdin.isatty():raise RuntimeError('Run in a terminal, or pass --yes for unattended setup.')
 return input(question+' [Y/n] ').strip().lower() in ('','y','yes','s','si','sì')
def atomic(path,data,mode=0o644):
 path.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
  tmp=P(f.name)
  try:
   f.write(data.encode() if isinstance(data,str) else data);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
   os.replace(tmp,path)
  finally:tmp.unlink(missing_ok=True)
def library_env(runtime):
 paths=[runtime,runtime/'lib']
 if (runtime/'deps').is_dir():paths.append(runtime/'deps')
 # Older private builds can no longer run --status or --stop after an ABI
 # change. Prefer the installed Arch libraries without editing the old release.
 if (SYSTEM_LIB/'libmpv.so.2').is_file() and any((p/'libmpv.so.2').exists() for p in paths):
  paths.insert(0,SYSTEM_LIB)
 if os.environ.get('LD_LIBRARY_PATH'):paths.append(os.environ['LD_LIBRARY_PATH'])
 return os.environ|{'LD_LIBRARY_PATH':os.pathsep.join(map(str,paths))}
def output(runtime,*args,app=APP):return subprocess.check_output([str(runtime/app),*args],env=library_env(runtime),text=True,timeout=60)
def process_nodes(state):return list(state['outputs'].values()) if 'outputs'in state else [state] if 'pid'in state else []
def identity(node,exe):
 try:
  proc=P('/proc',str(node['pid']));args=(proc/'cmdline').read_bytes().split(b'\0')
  role=b'--awww-render' if node.get('backend')=='awww' else b'--render'
  return node['pid']>1 and (proc/'stat').read_text().rsplit(')',1)[1].split()[19]==node['start'] and os.readlink(proc/'exe')==str(exe) and args[1:2]==[role]
 except (OSError,KeyError,IndexError,TypeError):return False

def verify(z):
 m=json.loads(z.read('manifest.json'));expected=set(m['files'])|{'manifest.json'}
 if not re.fullmatch(r'0\.\d+\.\d+-beta\.[1-9]\d*',m['release']):raise RuntimeError('Invalid beta release.')
 if len(z.namelist())!=len(expected) or set(z.namelist())!=expected:raise RuntimeError('Archive has unexpected/missing entries.')
 for name,digest in m['files'].items():
  path=P(name)
  if not path.parts or path.as_posix()!=name or path.is_absolute() or '..'in path.parts:raise RuntimeError('Invalid payload: '+name)
  if name.startswith('runtime/') and '.so' in path.name:
   if name not in ('runtime/liblinux-wallpaperengine-lib.so','runtime/libcef.so','runtime/libvk_swiftshader.so') and not re.fullmatch(r'runtime/lib/libkissfft-float\.so(?:\.\d+)*',name):
    raise RuntimeError('Unexpected runtime library: '+name)
  with z.open(name) as stream:
   if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:raise RuntimeError('Invalid payload: '+name)
 return m

def steam_runtime(stage,config):
 print('Downloading optional Valve Steamworks runtime (steamworks.js '+config['version']+').')
 print('Valve component terms: '+config['terms'])
 with urllib.request.urlopen(config['url'],timeout=60) as response:
  data=response.read(64*1024*1024+1)
 if len(data)>64*1024*1024 or sha(data)!=config['archive_sha256']:raise RuntimeError('Steam archive checksum mismatch; installation cancelled.')
 with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
  member=archive.getmember(config['member'])
  if not member.isfile() or member.size>4*1024*1024:raise RuntimeError('Invalid Steam library entry.')
  lib=archive.extractfile(member).read()
 if sha(lib)!=config['library_sha256']:raise RuntimeError('Steam library checksum mismatch.')
 target=stage/'lib/libsteam_api.so';target.write_bytes(lib)
 handle=ctypes.CDLL(str(target))
 for name in ['SteamAPI_InitFlat','SteamAPI_SteamUGC_v020','SteamAPI_ManualDispatch_Init']:getattr(handle,name)
 (stage/'licenses/STEAMWORKS.txt').write_text(config['notice']+'\n'+config['terms']+'\nSource: '+config['url']+'\n')

def prerequisite_check(deps,install=False,yes=False):
 if platform.system()!='Linux' or platform.machine()!='x86_64':raise RuntimeError('This release requires Arch Linux x86_64.')
 osrelease=platform.freedesktop_os_release()
 if osrelease.get('ID')!='arch' and 'arch'not in osrelease.get('ID_LIKE','').split():raise RuntimeError('This installer targets Arch Linux and Arch derivatives only.')
 required=tuple(map(int,deps['minimum_glibc'].split('.')))
 libc=platform.libc_ver()[1]
 if tuple(map(int,libc.split('.')[:2]))<required:raise RuntimeError('Update Arch first (sudo pacman -Syu). Required glibc >= '+deps['minimum_glibc'])
 missing=[pkg for pkg in deps['packages'] if subprocess.run(['pacman','-Q',pkg],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode]
 if missing:
  cmd=['sudo','pacman','-S','--needed',*missing]
  print('Missing Arch packages:\n  '+shlex.join(cmd))
  if not install:raise RuntimeError('Install these packages, or run this installer without --check.')
  if not ask('Install these dependencies with pacman? (no full system upgrade)',yes):raise RuntimeError('Dependencies not installed.')
  subprocess.run(cmd,check=True)
 for cmd in deps['required_commands']:
  if not shutil.which(cmd):raise RuntimeError('Required command missing: '+cmd)
 print(deps['desktop'])
 if not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):print('Notice: full desktop support has been tested on Hyprland only.')

def validate_runtime(stage,version,commit=None):
 # No development RPATH fallback: CMake installation rewrites app and engine paths.
 env=library_env(stage)
 check=subprocess.run(['ldd',str(stage/'wallpaper-studio')],env=env,text=True,capture_output=True,check=True)
 if 'not found'in check.stdout:raise RuntimeError('Unresolved runtime libraries:\n'+check.stdout)
 if output(stage,'--version').strip()!='Wallpaper Studio '+version:raise RuntimeError('Runtime version mismatch.')
 if commit and output(stage,'--build-commit').strip()!=commit:raise RuntimeError('Runtime commit mismatch.')
 with tempfile.TemporaryDirectory() as tmp:
  clean=env|{'HOME':tmp,**{'XDG_'+key+'_HOME':str(P(tmp)/key) for key in ('DATA','STATE','CONFIG','CACHE')}}
  subprocess.run([str(stage/'wallpaper-studio'),'--list'],env=clean,stdout=subprocess.DEVNULL,check=True,timeout=60)

def launcher_text(runtime,developer=False,legacy=False,fast_events=False,app=APP):
 directory=f'"$HOME/.local/share/{app}/runtime"' if legacy else shlex.quote(str(runtime))
 deps=':$runtime_dir/deps' if developer else ''
 events = """if [ "$#" = 5 ] && [ "$1" = --carousel-event ] && { [ "$4" != 1 ] || [ "$5" = commit ]; }; then
    /usr/bin/python3 -IS "$runtime_dir/carousel_event.py" "$2" "$3" "$4" "$5" && exit 0
fi
""" if fast_events else ''
 return f'''#!/bin/sh
runtime_dir={directory}
export LD_LIBRARY_PATH="$runtime_dir:$runtime_dir/lib{deps}${{LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}}"
cd "$runtime_dir" || exit 1
{events}exec "$runtime_dir/{app}" "$@"
'''

def menu_text(launcher,icon,legacy=False,app=APP):
 desktop_exec=str(launcher).replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$').replace('%','%%')
 desktop_icon=str(icon).replace('\\','\\\\').replace('\n','\\n').replace('\r','\\r')
 comment='Animated wallpaper library and Steam Workshop scenes' if legacy else 'Animated wallpapers and themed carousel'
 return f"""[Desktop Entry]
Type=Application
Name={app.replace('-',' ').title()}
Comment={comment}
Exec="{launcher if legacy else desktop_exec}"
Icon={desktop_icon}
Terminal=false
Categories=Settings;DesktopSettings;
StartupWMClass={app}
"""

def installation(base,launcher,app=APP):
 receipt=base/'installation.json'
 if any(c in str(base) for c in (':',';','\n','\r')) or any(c in str(launcher) for c in ('\n','\r')):
  raise RuntimeError('Installation path contains a library search separator or line break.')
 if launcher.is_symlink() or receipt.is_symlink():raise RuntimeError('Refusing to replace a linked launcher or receipt.')
 if not launcher.exists() and not receipt.exists():return None,{}
 # Old developer builds used a fixed path and could leave a stale beta receipt behind.
 if launcher.is_file() and launcher.read_bytes()==launcher_text(None,True,True,app=app).encode():
  return P.home()/'.local/share'/app/'runtime',{'kind':'developer'}
 if not receipt.is_file():raise RuntimeError('Unrecognized launcher. Move it aside before installing.')
 state=json.loads(receipt.read_text());runtime=P(state['runtime'])
 if runtime.parent!=base/'releases' or runtime.name=='..' or runtime.is_symlink() or (base/'releases').is_symlink() or (runtime/app).is_symlink():
  raise RuntimeError('Invalid installation receipt.')
 expected=launcher_text(runtime,state.get('kind')=='developer',fast_events=state.get('fast_events',False),app=app)
 if not launcher.is_file() or launcher.read_bytes()!=expected.encode():
  raise RuntimeError('Launcher was modified or no longer matches the receipt. Preserving installation.')
 return runtime,state

def previous_installation(base,launcher):
 runtime,state=installation(base,launcher)
 if not runtime:
  runtime,state=installation(base.parent/FORMER,launcher.with_name(FORMER),FORMER)
  if runtime:return runtime,state,FORMER
 return runtime,state,APP

def menu_paths(data,app=APP):
 return data/'applications'/f'{app}.desktop',data/'icons/hicolor/scalable/apps'/f'{app}.svg'

def managed(path,launcher,icon,state,svg,app=APP):
 if path.is_symlink():return False
 if not path.exists():return True
 if not path.is_file() or not state:return False
 contents=path.read_bytes()
 if sha(contents)==state.get('files',{}).get(path.name):return True
 # Legacy receipts predate hashes. Only recognize generated content.
 if path==icon:return 'files' not in state and contents==svg
 return any(contents==menu_text(launcher,name,legacy,app).encode() for name in (icon,app) for legacy in (False,True))

def uninstall(base,launcher,data,yes,svg=b''):
 runtime,state=installation(base,launcher)
 if not runtime or state.get('kind','beta')!='beta':raise RuntimeError('No matching beta installation. Existing developer installs are left untouched.')
 if not ask('Remove Wallpaper Studio? Your wallpapers and preferences will be kept.',yes):return
 desktop,icon=menu_paths(data)
 subprocess.run([str(runtime/'wallpaper-studio'),'--stop'],env=library_env(runtime),check=True,timeout=60)
 for path in (desktop,icon):
  if managed(path,launcher,icon,state,svg):path.unlink(missing_ok=True)
  else:print('Keeping modified file:',path)
 alias=launcher.with_name(FORMER)
 if state.get('compat_launcher') and alias.is_symlink() and alias.readlink()==launcher:alias.unlink()
 launcher.unlink();(base/'installation.json').unlink()
 print('Removed beta launcher. Settings, startup hooks, shortcuts and runtime backups kept in your profile.')

def retire(nodes,exe):
 for node in nodes:
  try:
   fd=os.pidfd_open(node['pid'])
   try:
    if identity(node,exe):signal.pidfd_send_signal(fd,signal.SIGTERM)
   finally:os.close(fd)
  except ProcessLookupError:pass
  except OSError as error:print('Renderer could not be retired: '+str(error),file=sys.stderr)

def wallpaper_map(status):
 return {name:n['path'] for name,n in status.get('outputs',{'':status}).items()}

def publish(base,launcher,data,extracted,release,svg,developer=False):
 old_runtime,state,app=previous_installation(base,launcher)
 state_dir=P(os.environ.get('XDG_STATE_HOME') or P.home()/'.local/state')/APP
 config_dir=P(os.environ.get('XDG_CONFIG_HOME') or P.home()/'.config')/APP
 with ExitStack() as rollback, ExitStack() as locks:
  if app==FORMER:
   previous=data/FORMER
   if previous.is_dir():
    lock=locks.enter_context((previous/'installer.lock').open('a'))
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError('Another installer is running.')
    old_runtime,state=installation(previous,launcher.with_name(FORMER),FORMER)
    if not old_runtime:raise RuntimeError('Previous installation changed. Retry the upgrade.')
   # Keep canonical media paths (including profile keys) and shared controller locks.
   # Never link the whole data directory: releases and receipts must stay separate.
   links={p:p.with_name(FORMER) for p in (config_dir,state_dir)}
   links.update({base/name:previous/name for name in ('wallpapers','app-backgrounds','integrations')})
   for new,old in links.items():
    if not old.is_dir():continue
    if new.is_dir() and new.samefile(old):continue
    if new.exists() or new.is_symlink():raise RuntimeError('Profiles overlap. Preserving both directories: '+str(new)+' and '+str(old))
    new.symlink_to(old.absolute(),target_is_directory=True)
    rollback.callback(new.unlink,missing_ok=True)
  commit_install(base,launcher,data,extracted,release,svg,developer,old_runtime,state,app,state_dir,config_dir)
  rollback.pop_all()
 print('Installed '+release+'. Open Wallpaper Studio from the applications menu.\nLauncher: '+str(launcher))
 try:subprocess.run([str(launcher),'--autostart','repair'],check=True,timeout=10,stdout=subprocess.DEVNULL)
 except (OSError,subprocess.SubprocessError):print('Could not update existing wallpaper startup hook. Check Settings → General.')
 print('Previous runtime backups and all preferences kept. Autostart preference and global shortcuts unchanged.')
 return state_dir

def commit_install(base,launcher,data,extracted,release,svg,developer,old_runtime,state,app,state_dir,config_dir):
 old=json.loads(output(old_runtime,'--status',app=app)) if old_runtime else {}
 active=process_nodes(old) if old.get('alive') else []
 old_exe=old_runtime/app if old_runtime else None
 if old.get('alive') and (not active or not all(identity(n,old_exe) for n in active)):
  previous=P(state.get('previous_runtime',''))
  if not active or (previous.parent!=data/app/'releases' and previous!=P.home()/'.local/share'/app/'runtime') or not all(identity(n,previous/app) for n in active):
   raise RuntimeError('Cannot safely identify all existing renderers. Close them before upgrading.')
  old_exe=previous/app
 desktop,icon=menu_paths(data);receipt=base/'installation.json'
 running=state_dir/'running.json'
 config=config_dir/'settings.json'
 releases=base/'releases'
 if releases.is_symlink():raise RuntimeError('Refusing a linked release directory.')
 releases.mkdir(exist_ok=True)
 runtime=releases/(release+('-developer-' if developer else '-')+str(time.time_ns()))
 backups=base/'installer-backups'/str(time.time_ns());backups.mkdir(mode=0o700,parents=True)
 resources={icon:svg,desktop:menu_text(launcher,icon).encode()}
 for path in list(resources):
  if not managed(path,launcher,icon,state if app==APP else {},svg):
   print('Keeping modified file:',path)
   del resources[path]
 files={path.name:sha(content) for path,content in resources.items()}
 fast_events=(extracted/'carousel_event.py').is_file()
 resources[launcher]=launcher_text(runtime,developer,fast_events=fast_events)
 info={'version':release,'kind':'developer' if developer else 'beta','runtime':str(runtime),'backup':str(backups),'files':files}
 if fast_events:info['fast_events']=True
 if old_runtime:info['previous_runtime']=str(old_runtime)
 alias=launcher.with_name(FORMER)
 # An uninstall keeps the linked profile and the user's opt-in hooks. Restore
 # their compatibility command on reinstall only if the name is still free.
 reinstall=not old_runtime and not os.path.lexists(alias) and any(
  path.is_symlink() and path.readlink()==path.with_name(FORMER).absolute() for path in (config_dir,state_dir))
 if app==FORMER or reinstall or state.get('compat_launcher'):info['compat_launcher']=True
 if app==FORMER:
  old_desktop,old_icon=menu_paths(data,FORMER)
  if managed(old_desktop,alias,old_icon,state,None,FORMER):
   resources[old_desktop]=None
   if managed(old_icon,alias,old_icon,state,None,FORMER):resources[old_icon]=None
  else:print('Keeping modified file:',old_desktop)
  resources[data/FORMER/'installation.json']=None
 if app==FORMER or reinstall:resources[alias]=launcher
 resources[receipt]=json.dumps(info,indent=2)+'\n'
 originals={}
 for path in [*resources,running,config]:
  if path.is_symlink():raise RuntimeError('Refusing to replace linked file: '+str(path))
  if path.exists():
   originals[path]=(path.read_bytes(),path.stat().st_mode&0o777)
   name='launcher' if path==launcher else 'previous-installation.json' if path==data/FORMER/'installation.json' else path.name
   atomic(backups/name,originals[path][0],0o600)
 extracted.rename(runtime)
 changed=[]
 try:
  if active:
   changed.extend((running,config))
   print('Starting the replacement wallpaper before stopping the previous renderer…')
   with (backups/'restore.log').open('w') as log:subprocess.run([str(runtime/'wallpaper-studio'),'--restore'],env=library_env(runtime),stdout=log,stderr=log,check=True,timeout=90)
   fresh=json.loads(output(runtime,'--status'))
   if not fresh.get('alive') or not process_nodes(fresh) or wallpaper_map(fresh)!=wallpaper_map(old) or not all(identity(n,runtime/'wallpaper-studio') for n in process_nodes(fresh)):
    raise RuntimeError('Replacement renderer not ready on the same outputs and wallpapers.')
  for path,content in resources.items():
   if content is None:path.unlink(missing_ok=True)
   elif path==alias and reinstall:alias.symlink_to(launcher)
   elif path==alias:
    with tempfile.TemporaryDirectory(dir=alias.parent) as tmp:
     link=P(tmp)/FORMER;link.symlink_to(launcher);os.replace(link,alias)
   else:atomic(path,content,0o755 if path==launcher else 0o600 if path==receipt else 0o644)
   changed.append(path)
 except BaseException:
  # A partial restore may leave both generations in running.json. Never stop the old one.
  if active and running.exists():
   try:retire(process_nodes(json.loads(running.read_bytes())),runtime/'wallpaper-studio')
   except (ValueError,OSError,KeyError,TypeError) as error:print('Renderer cleanup failed:',error,file=sys.stderr)
  for path in reversed(changed):
   try:
    if path in originals:atomic(path,*originals[path])
    else:path.unlink(missing_ok=True)
   except OSError as error:print('Rollback failed:',error,'Backup:',backups,file=sys.stderr)
  # Only this transaction's newly staged files are eligible for cleanup.
  shutil.rmtree(runtime,ignore_errors=True)
  raise
 if active:retire(active,old_exe)

def cef_locales():
 # These packs localize Chromium internals only. All application translations
 # are embedded in the executable. Keep the CEF fallback on every machine.
 selected={'en-US'}
 for key in ('LC_ALL','LC_MESSAGES','LANG','LANGUAGE'):
  for entry in os.environ.get(key,'').split(':'):
   locale=entry.split('.')[0].split('@')[0].replace('_','-')
   selected.update((locale,locale.split('-')[0]))
 return {f'runtime/locales/{name}{suffix}.pak' for name in selected for suffix in ('','_FEMININE','_MASCULINE','_NEUTER')}

def install(z,m,args):
 home=P.home();data=P(os.environ.get('XDG_DATA_HOME') or home/'.local/share').resolve();base=data/'wallpaper-studio';launcher=home/'.local/bin/wallpaper-studio'
 base.mkdir(parents=True,exist_ok=True)
 with (base/'installer.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise RuntimeError('Another installer is running.')
  if args.uninstall:return uninstall(base,launcher,data,args.yes,z.read('wallpaper-studio.svg'))
  deps=json.loads(z.read('arch-dependencies.json'));prerequisite_check(deps,install=not args.check,yes=args.yes)
  with tempfile.TemporaryDirectory(prefix='.beta-stage-',dir=base) as tmp:
   extracted=P(tmp)
   selected=cef_locales()
   for name in m['files']:
    if not name.startswith('runtime/'):continue
    if name.startswith('runtime/locales/') and name.endswith('.pak') and name not in selected and not getattr(args,'all_cef_locales',False):continue
    dest=extracted/P(name).relative_to('runtime');dest.parent.mkdir(parents=True,exist_ok=True)
    with z.open(name) as source,dest.open('wb') as target:
     shutil.copyfileobj(source,target,length=1024*1024)
    if name=='runtime/wallpaper-studio':dest.chmod(0o755)
   if not args.skip_steam and not args.check:
    if ask('Prepare Steam Workshop support by downloading the separate Valve runtime?',args.yes):steam_runtime(extracted,json.loads(z.read('steam-runtime.json')))
    else:print('Workshop search/download will need libsteam_api.so; local media remain available.')
   validate_runtime(extracted,m['version'],m.get('source_commit'))
   if args.check:print('Integrity, dependencies and runtime smoke checks passed. No installation changed.');return
   if not ask('Install Wallpaper Studio '+m['release']+' in your user profile?',args.yes):return
   state_dir=publish(base,launcher,data,extracted,m['release'],z.read('wallpaper-studio.svg'))
   if not args.no_launch:
    log_dir=state_dir;log_dir.mkdir(parents=True,exist_ok=True)
    with (log_dir/'beta-launch.log').open('a') as log:subprocess.Popen([str(launcher)],stdout=log,stderr=log,start_new_session=True)

def main():
 parser=argparse.ArgumentParser(description='Wallpaper Studio — Arch Linux x86_64 installer')
 for flag,help_ in [('yes','Accept installer prompts (pacman may still request authentication/confirmation).'),('check','Verify payload, dependencies and CLI without installing.'),('no-launch','Do not open the UI after installation.'),('skip-steam','Do not download the optional Valve Workshop runtime.'),('uninstall','Remove launcher/menu; retain data and runtime backups.')]:parser.add_argument('--'+flag,action='store_true',help=help_)
 parser.add_argument('--all-cef-locales',action='store_true',help='Install Chromium language packs for other locales too.')
 args=parser.parse_args(sys.argv[2:])
 if os.geteuid()==0:raise RuntimeError('Run as your desktop user, without sudo. Only dependency installation uses sudo.')
 with zipfile.ZipFile(sys.argv[1]) as z:
  print('Checking installer integrity…');m=verify(z);install(z,m,args)
if __name__=='__main__':
 try:main()
 except (RuntimeError,OSError,ValueError,subprocess.SubprocessError,zipfile.BadZipFile) as e:print('Installation failed: '+str(e),file=sys.stderr);sys.exit(1)
