#!/usr/bin/env python3
"""Installer contract tests. No system packages, personal state or renderers are touched."""
import importlib.util,io,json,pathlib,tempfile,unittest,zipfile
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('installer',ROOT/'scripts/beta-install.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def archive(files,extra=None):
 data=io.BytesIO();manifest={'version':'0.24.0','release':'0.24.0-beta.1','files':{k:mod.sha(v) for k,v in files.items()}}
 with zipfile.ZipFile(data,'w')as z:
  z.writestr('manifest.json',json.dumps(manifest))
  for name,content in files.items():z.writestr(name,content)
  if extra:z.writestr(*extra)
 data.seek(0);return zipfile.ZipFile(data)
class InstallerTest(unittest.TestCase):
 def test_private_mpv_does_not_block_status_or_stop(self):
  import subprocess
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp)
   system=root/'system';system.mkdir()
   # The old library needs a dependency that has been removed by a system upgrade.
   def build(target,source,*args):
    subprocess.run(['cc','-x','c','-','-o',target,*args],input=source,text=True,check=True)
   build(system/'libmpv.so.2','int version(void){return 4;}','-shared')
   build(root/'wallpaper-studio','extern int version(void); int main(void){return version()!=4;}', '-L'+str(system),'-l:libmpv.so.2')
   for directory in ('deps','lib'):
    private=root/directory;private.mkdir()
    build(private/'libobsolete.so','int old(void){return 3;}','-shared')
    build(private/'libmpv.so.2','extern int old(void); int version(void){return old();}', '-shared','-L'+str(private),'-lobsolete')
    (private/'libobsolete.so').unlink()
    with self.subTest(directory=directory),patch.dict(mod.os.environ,LD_LIBRARY_PATH=''):
     broken=subprocess.run([root/'wallpaper-studio'],env={'LD_LIBRARY_PATH':str(private)},capture_output=True)
     self.assertIn(b'libobsolete.so',broken.stderr)
     with patch.object(mod,'SYSTEM_LIB',system):
      mod.output(root,'--status')
      subprocess.run([root/'wallpaper-studio','--stop'],env=mod.library_env(root),check=True)
     self.assertTrue((private/'libmpv.so.2').is_file())
    (private/'libmpv.so.2').unlink()
 def test_system_media_dependencies(self):
  deps=json.loads((ROOT/'packaging/arch-dependencies.json').read_text())
  self.assertTrue({'mpv','glfw','glew','ffmpeg'}<=set(deps['packages']))
 def test_archive_rejects_private_system_libraries(self):
  for name in ('runtime/lib/libmpv.so.2','runtime/deps/libdisplay-info.so.3','runtime/libglfw.so.3'):
   with self.subTest(name=name),archive({name:b'fixture'})as z:
    with self.assertRaisesRegex(RuntimeError,'Unexpected runtime library'):mod.verify(z)
 def test_rename_upgrade_and_rollback(self):
  from subprocess import CalledProcessError
  for developer in (False,True):
   with self.subTest(developer=developer),tempfile.TemporaryDirectory() as d:
    home=pathlib.Path(d);data=home/'custom data';base=data/'wallpaper-studio'
    env={'HOME':d,'XDG_DATA_HOME':str(data),'XDG_STATE_HOME':str(home/'state'),'XDG_CONFIG_HOME':str(home/'config')}
    old=data/'wallpaper-lab';runtime=old/'releases/v1';runtime.mkdir(parents=True)
    launcher=home/'.local/bin/wallpaper-studio';alias=launcher.with_name('wallpaper-lab')
    original=mod.launcher_text(runtime,developer,fast_events=True).replace('/wallpaper-studio"', '/wallpaper-lab"')
    mod.atomic(alias,original,0o755)
    entry=data/'applications/wallpaper-lab.desktop';icon=data/'icons/hicolor/scalable/apps/wallpaper-lab.svg'
    mod.atomic(entry,mod.menu_text(alias,icon).replace('Wallpaper Studio','Wallpaper Lab').replace('StartupWMClass=wallpaper-studio','StartupWMClass=wallpaper-lab'))
    mod.atomic(icon,'custom' if developer else 'old')
    receipt=old/'installation.json'
    mod.atomic(receipt,json.dumps({'runtime':str(runtime),'kind':'developer' if developer else 'beta',
                                'fast_events':True,'files':{entry.name:mod.sha(entry.read_bytes()),icon.name:mod.sha(b'old')}}))
    prefs=home/'config/wallpaper-lab/settings.json';running=home/'state/wallpaper-lab/running.json'
    mod.atomic(prefs,'{"sentinel":true}');mod.atomic(running,'{"pid":2}')
    mod.atomic(old/'wallpapers/local/project.json','{}')
    originals={p:p.read_bytes() for p in (entry,icon,alias,receipt,prefs,running)}
    def publish(dev):
     stage=base/'stage';stage.mkdir(parents=True)
     mod.publish(base,launcher,data,stage,'0.34.0-beta.6',b'studio',dev)
    def fail_restore(cmd,**kwargs):
     if '--restore' in cmd:
      (home/'config/wallpaper-studio/settings.json').write_text('partial')
      (home/'state/wallpaper-studio/running.json').write_text('{}')
      raise CalledProcessError(1,cmd)
    with patch.dict(mod.os.environ,env),patch.object(mod,'output',return_value='{"alive":true,"pid":2}') as status, \
         patch.object(mod,'identity',return_value=True) as identity,patch.object(mod.subprocess,'run',side_effect=fail_restore):
     with self.assertRaises(CalledProcessError):publish(developer)
     self.assertEqual(identity.call_args.args[1],runtime/'wallpaper-lab')
     self.assertEqual(originals,{p:p.read_bytes() for p in originals})
     for path in (launcher,base/'wallpapers',home/'state/wallpaper-studio',home/'config/wallpaper-studio'):
      self.assertFalse(mod.os.path.lexists(path))
     status.return_value='{"alive":false}'
     atomic=mod.atomic
     def fail_receipt(path,*args):
      if path==base/'installation.json':raise OSError('fixture')
      atomic(path,*args)
     with patch.object(mod,'atomic',side_effect=fail_receipt),self.assertRaises(OSError):publish(developer)
     self.assertEqual(originals,{p:p.read_bytes() for p in originals})
     self.assertFalse(alias.is_symlink());self.assertFalse(launcher.exists())
     conflict=home/'state/wallpaper-studio'
     conflict.mkdir()
     with self.assertRaisesRegex(RuntimeError,'Profiles overlap'):publish(developer)
     self.assertFalse(mod.os.path.lexists(home/'config/wallpaper-studio'))
     self.assertTrue(conflict.is_dir());conflict.rmdir();(base/'stage').rmdir()
     publish(developer)
     self.assertFalse(entry.exists());self.assertEqual(icon.exists(),developer)
     if developer:self.assertEqual(icon.read_text(),'custom')
     self.assertTrue((base/'wallpapers/local/project.json').samefile(old/'wallpapers/local/project.json'))
     self.assertTrue((home/'config/wallpaper-studio/settings.json').samefile(prefs))
     self.assertTrue((home/'state/wallpaper-studio/running.json').samefile(running))
     self.assertTrue(alias.is_symlink() and alias.samefile(launcher))
     self.assertEqual(json.loads((base/'installation.json').read_text())['previous_runtime'],str(runtime))
     publish(False)
     mod.uninstall(base,launcher,data,True)
     self.assertFalse(mod.os.path.lexists(alias));self.assertTrue(runtime.exists())
     self.assertEqual(prefs.read_bytes(),originals[prefs])
     self.assertFalse(receipt.exists())
     publish(False)
     self.assertTrue(alias.is_symlink() and alias.samefile(launcher))
     self.assertTrue((home/'config/wallpaper-studio/settings.json').samefile(prefs))
     mod.uninstall(base,launcher,data,True)
     self.assertFalse(mod.os.path.lexists(alias))
 def test_chromium_languages(self):
  with patch.dict(mod.os.environ,{'LANG':'it_IT.UTF-8','LANGUAGE':'de:pt_BR'},clear=True):
   self.assertTrue({'runtime/locales/it.pak','runtime/locales/it_FEMININE.pak','runtime/locales/en-US.pak','runtime/locales/de.pak','runtime/locales/pt-BR.pak'}<=mod.cef_locales())
   self.assertNotIn('runtime/locales/ja.pak',mod.cef_locales())
 def test_valid_manifest(self):
  with archive({'runtime/wallpaper-studio':b'fixture'})as z:self.assertEqual(mod.verify(z)['version'],'0.24.0')
 def test_tampered_payload_rejected(self):
  with archive({'runtime/wallpaper-studio':b'fixture'},('runtime/wallpaper-studio',b'tampered'))as z:
   with self.assertRaises(RuntimeError):mod.verify(z)
 def test_unknown_entry_rejected(self):
  with archive({'runtime/wallpaper-studio':b'fixture'},('private-data',b'no'))as z:
   with self.assertRaises(RuntimeError):mod.verify(z)
 def test_traversal_rejected(self):
  with archive({'../outside':b'no'})as z:
   with self.assertRaises(RuntimeError):mod.verify(z)
 def test_wrong_process_not_owned(self):
  self.assertFalse(mod.identity({'pid':1,'start':'wrong'},pathlib.Path('/bin/false')))
 def test_native_and_awww_process_roles(self):
  with patch.object(mod.P,'read_text',return_value='2 (name) '+'x '*19+'123'),patch.object(mod.os,'readlink',return_value='/runtime/wallpaper-studio'):
   for role,backend,expected in [(b'--render','native',True),(b'--awww-render','awww',True),(b'--awww-render','native',False),(b'--render','awww',False),(b'--apply\0--render','native',False)]:
    with self.subTest(role=role,backend=backend),patch.object(mod.P,'read_bytes',return_value=b'wallpaper-studio\0'+role+b'\0args\0'):
     self.assertEqual(mod.identity({'pid':2,'start':'123','backend':backend},'/runtime/wallpaper-studio'),expected)
 def test_edited_launcher_never_executed_by_uninstall(self):
  with tempfile.TemporaryDirectory() as d:
   data=pathlib.Path(d);base=data/'wallpaper-studio';launcher=data/'launcher'
   mod.atomic(launcher,'user-owned file')
   mod.atomic(base/'installation.json',json.dumps({'runtime':str(base/'releases/v1')}))
   with patch.object(mod.subprocess,'run') as command:
    with self.assertRaises(RuntimeError):mod.uninstall(base,launcher,data,True)
    self.assertTrue(launcher.exists());command.assert_not_called()
 def test_atomic_update_ignores_stale_temporary_link(self):
  with tempfile.TemporaryDirectory() as d:
   file=pathlib.Path(d)/'launcher';other=file.with_name('other');other.write_text('keep')
   file.with_suffix('.new').symlink_to(other)
   mod.atomic(file,'new')
   self.assertEqual(other.read_text(),'keep')
 def test_atomic_update(self):
  with tempfile.TemporaryDirectory()as d:
   file=pathlib.Path(d)/'launcher';mod.atomic(file,'first',0o755);mod.atomic(file,'second',0o755)
   self.assertEqual(file.read_text(),'second');self.assertEqual(file.stat().st_mode&0o777,0o755)
 def test_menu_icon_on_install_upgrade_and_uninstall(self):
  from argparse import Namespace
  from subprocess import CompletedProcess
  args=Namespace(uninstall=False,check=False,yes=True,skip_steam=True,no_launch=True)
  with tempfile.TemporaryDirectory() as d:
   home=pathlib.Path(d).resolve()
   data=home/'custom data'
   desktop=data/'applications/wallpaper-studio.desktop'
   icon=data/'icons/hicolor/scalable/apps/wallpaper-studio.svg'
   env={'XDG_DATA_HOME':str(data),'XDG_STATE_HOME':str(home/'state'),'XDG_CONFIG_HOME':str(home/'config')}
   with patch.dict(mod.os.environ,env),patch.object(mod.P,'home',return_value=home), \
        patch.object(mod,'prerequisite_check'),patch.object(mod,'validate_runtime'), \
        patch.object(mod.subprocess,'run',return_value=CompletedProcess([],0,'{"alive":false}')):
    for svg in (b'<svg id="first"/>',b'<svg id="updated"/>'):
     files={'runtime/wallpaper-studio':b'fixture','arch-dependencies.json':b'{}','wallpaper-studio.svg':svg}
     if b'updated' in svg:files['runtime/carousel_event.py']=b'# fixture'
     with archive(files) as z:
      manifest=mod.verify(z)
      mod.install(z,manifest,args)
      launcher=home/'.local/bin/wallpaper-studio'
      runtime,receipt=mod.installation(data/'wallpaper-studio',launcher)
      self.assertEqual(receipt.get('fast_events',False),b'updated' in svg)
      self.assertEqual('carousel_event.py' in launcher.read_text(),b'updated' in svg)
      lines=desktop.read_text().splitlines()
      self.assertEqual([s for s in lines if s.startswith('Icon=')],['Icon='+str(icon)])
      self.assertIn('StartupWMClass=wallpaper-studio',lines)
      self.assertEqual(icon.read_bytes(),svg)
      if svg==b'<svg id="first"/>':
       # Simulate the legacy menu entry that used an icon theme lookup.
       desktop.write_text(desktop.read_text().replace(str(icon),'wallpaper-studio'))
      else:
       args.uninstall=True
       mod.install(z,manifest,args)
    self.assertFalse(desktop.exists())
    self.assertFalse(icon.exists())
 def test_failed_upgrade_preserves_previous_renderer_and_launcher(self):
  from argparse import Namespace
  with tempfile.TemporaryDirectory()as d:
   home=pathlib.Path(d);data=home/'data';base=data/'wallpaper-studio';oldexe=home/'.local/share/wallpaper-studio/runtime/wallpaper-studio';oldexe.parent.mkdir(parents=True);oldexe.write_text('old executable')
   launcher=home/'.local/bin/wallpaper-studio';old_launcher=mod.launcher_text(None,True,True);mod.atomic(launcher,old_launcher,0o755)
   state=home/'state/wallpaper-studio/running.json';state.parent.mkdir(parents=True);state.write_text('{"previous":"state"}');before=state.read_bytes()
   desktop=data/'applications/wallpaper-studio.desktop';mod.atomic(desktop,'original menu')
   old={'pid':__import__('os').getpid(),'start':'start','path':'fixture','alive':True}
   def fake_run(cmd,**kwargs):
    from subprocess import CompletedProcess,CalledProcessError
    if '--status'in cmd:return CompletedProcess(cmd,0,json.dumps(old),'')
    if '--restore'in cmd:
     state.write_text('{"partial":"new renderer state"}');mod.atomic(home/'config/wallpaper-studio/settings.json','partial');raise CalledProcessError(1,cmd)
    return CompletedProcess(cmd,0,'','')
   files={'runtime/wallpaper-studio':b'new fixture','arch-dependencies.json':b'{}','wallpaper-studio.svg':b'<svg/>'}
   with archive(files)as z,patch.dict(mod.os.environ,{'XDG_DATA_HOME':str(data),'XDG_STATE_HOME':str(home/'state'),'XDG_CONFIG_HOME':str(home/'config')}),patch.object(mod.P,'home',return_value=home),patch.object(mod,'prerequisite_check'),patch.object(mod,'validate_runtime'),patch.object(mod.subprocess,'run',side_effect=fake_run),patch.object(mod.os,'kill')as kill,patch.object(mod.os,'readlink',return_value=str(oldexe)),patch.object(mod,'identity',return_value=True):
    m=mod.verify(z)
    with self.assertRaises(mod.subprocess.CalledProcessError):mod.install(z,m,Namespace(uninstall=False,check=False,yes=True,skip_steam=True,no_launch=True))
    self.assertEqual(launcher.read_text(),old_launcher);self.assertEqual(state.read_bytes(),before);self.assertEqual(desktop.read_text(),'original menu');kill.assert_not_called()
    self.assertFalse((home/'config/wallpaper-studio/settings.json').exists())
 def test_mixed_install_and_user_files(self):
  with tempfile.TemporaryDirectory() as d:
   home=pathlib.Path(d);data=home/'data';base=data/'wallpaper-studio';launcher=home/'bin/app'
   env={'XDG_STATE_HOME':str(home/'state'),'XDG_CONFIG_HOME':str(home/'config')}
   with patch.dict(mod.os.environ,env),patch.object(mod,'output',return_value='{"alive":false}'),patch.object(mod.subprocess,'run') as command:
    def publish(developer):
     stage=base/'stage';stage.mkdir(parents=True)
     mod.publish(base,launcher,data,stage,'0.30.0-beta.1',b'icon',developer)
    publish(False)
    receipt=base/'installation.json';stale=receipt.read_bytes()
    desktop,icon=mod.menu_paths(data);desktop.write_text('custom');icon.write_text('personal')
    publish(True)
    developer=receipt.read_bytes()
    command.reset_mock()
    for previous in [stale,developer]:
     receipt.write_bytes(previous)
     with self.assertRaises(RuntimeError):mod.uninstall(base,launcher,data,True)
     self.assertTrue(launcher.exists());command.assert_not_called()
    publish(False)
    mod.uninstall(base,launcher,data,True)
    self.assertEqual(desktop.read_text(),'custom');self.assertEqual(icon.read_text(),'personal')
    self.assertFalse(launcher.exists())
 def test_failed_publication_rolls_back_menu_launcher_receipt(self):
  with tempfile.TemporaryDirectory() as d:
   home=pathlib.Path(d);data=home/'data';base=data/'wallpaper-studio';launcher=home/'bin/app';receipt=base/'installation.json'
   env={'XDG_STATE_HOME':str(home/'state'),'XDG_CONFIG_HOME':str(home/'config')}
   with patch.dict(mod.os.environ,env),patch.object(mod,'output',return_value='{"alive":false}'),patch.object(mod.subprocess,'run'):
    stage=base/'stage';stage.mkdir(parents=True)
    mod.publish(base,launcher,data,stage,'0.30.0-beta.1',b'icon')
    originals={p:p.read_bytes() for p in (launcher,receipt,*mod.menu_paths(data))}
    atomic=mod.atomic
    def fail_receipt(path,*args):
     if path==receipt:raise OSError('fixture')
     atomic(path,*args)
    stage.mkdir()
    with patch.object(mod,'atomic',side_effect=fail_receipt),self.assertRaises(OSError):
     mod.publish(base,launcher,data,stage,'0.30.1-beta.1',b'new-icon',True)
    self.assertEqual(originals,{p:p.read_bytes() for p in originals})
if __name__=='__main__':unittest.main()
