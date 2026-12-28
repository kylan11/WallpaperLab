"""Dedicated greetd compositor session with bounded startup and native fallback."""
from pathlib import Path
import json,os,re,select,signal,socket,subprocess,sys,syslog,tempfile,time

EXIT_GRACE=5.0
STOP_GRACE=5.0


def monitor_rule(screen,preferred=False):
    name=screen.get('name','')
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",name):raise ValueError("Invalid saved monitor name")
    width,height=int(screen['width']),int(screen['height']);x,y=int(screen['x']),int(screen['y']);scale=float(screen.get('scale',1));transform=int(screen.get('transform',0))
    if not(0<width<=32768 and 0<height<=32768 and .25<=scale<=8 and 0<=transform<=7):raise ValueError('Invalid saved monitor geometry')
    rate=float(screen.get('refreshRate',0))
    mode=f'{width}x{height}'
    if 1<=rate<=1000:mode+=f'@{rate:.3f}'
    if preferred:mode="preferred"
    return 'hl.monitor({output=%s,disabled=false,mode=%s,position=%s,scale=%s,transform=%d})'%(json.dumps(name),json.dumps(mode),json.dumps(f'{x}x{y}'),scale,transform)


def compositor_config(bundle,inside_command):
    d=json.loads((bundle/'login.json').read_text())
    lines=['hl.monitor({output="",mode="preferred",position="auto",scale=1})',
           'hl.config({ animations={enabled=false}, xwayland={enabled=false}, misc={disable_hyprland_logo=true,disable_splash_rendering=true,mouse_move_enables_dpms=true,key_press_enables_dpms=true}, ecosystem={enforce_permissions=true} })',
           'hl.permission(".*", "screencopy", "deny")','hl.permission(".*", "plugin", "deny")']
    screens=d.get('monitors',[])
    primary=d.get('ui_primary') if d.get('ui_outputs')=='primary' else None
    if primary and any(screen.get('name')==primary for screen in screens):
        # Prefer the form's output without changing the saved panorama geometry.
        screens=sorted(screens,key=lambda screen:screen.get('name')!=primary)
        lines.append('hl.config({cursor={default_monitor='+json.dumps(primary)+'}})')
    for screen in screens:lines.append(monitor_rule(screen))
    lines.append('hl.on("hyprland.start",function() hl.exec_cmd('+json.dumps(inside_command)+') end)')
    return '\n'.join(lines)+'\n'


def panel_device(drm=Path('/sys/class/drm'),devices=Path('/dev/dri')):
    """Avoid waking an unused second GPU in a panel-only laptop greeter."""
    try:
        cards=[p.name for p in drm.glob('card*') if re.fullmatch(r'card[0-9]+',p.name)]
        if len(cards)<2:return None
        connected=[]
        for path in drm.glob('card*-*/status'):
            status=path.read_text().strip()
            if status=='connected':connected.append(path.parent.name)
            elif status!='disconnected':return None
        if len(connected)!=1 or not re.fullmatch(r'card[0-9]+-eDP-[0-9]+',connected[0]):return None
        card=connected[0].split('-')[0]
        if (drm/card/'device/driver').resolve().name not in ('i915','xe','amdgpu'):return None
        device=devices/card
        return str(device) if device.exists() else None
    except OSError:return None


def compositor_command(work,config):
    # This private bus has no service directories. Portal and file-manager
    # activation belong to the desktop and can outlive the greeter compositor.
    bus=work/'greeter-bus.conf'
    bus.write_text("""<busconfig>
  <type>session</type><listen>unix:tmpdir=/tmp</listen><auth>EXTERNAL</auth>
  <policy context="default">
    <allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/>
  </policy>
</busconfig>
""")
    return ['dbus-run-session','--config-file='+str(bus),'--','start-hyprland','--','--config',str(config)]


def greeter_environment(work,state):
    # This private compositor should not start a normal user's desktop services.
    env=os.environ|{'XDG_CONFIG_HOME':str(work/'config'),'XDG_CACHE_HOME':str(state/'cache'),
        'XDG_STATE_HOME':str(state/'state'),'WALLPAPER_STUDIO_LOGIN_STATE':str(state),
        'XDG_SESSION_TYPE':'wayland','HYPRLAND_NO_SD_VARS':'1','HYPRLAND_NO_SD_TARGET':'1',
        'HYPRLAND_NO_SD_NOTIFY':'1'}
    for key in ['WAYLAND_DISPLAY','DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','DBUS_SESSION_BUS_ADDRESS','LD_PRELOAD','LD_LIBRARY_PATH']:env.pop(key,None)
    panel=panel_device()
    if panel:env.setdefault('AQ_DRM_DEVICES',panel)
    return env


def process_identity(pid):
    proc=Path('/proc',str(pid))
    return ((proc/'stat').read_text().rsplit(')',1)[1].split()[19],str((proc/'exe').resolve()))

def wait_group_exit(leader,fd,timeout):
    # Keep the original leader unreaped so the group ID cannot be reused.
    # Only a forced shutdown reaches this scan, never the normal login path.
    deadline=time.monotonic()+timeout
    if not select.select([fd],[],[],timeout)[0]:return False
    while True:
        for entry in os.listdir('/proc'):
            if not entry.isdecimal():continue
            pid=int(entry)
            if pid==leader:continue
            try:
                if os.getpgid(pid)!=leader or os.getsid(pid)!=leader:continue
                state=Path('/proc',entry,'stat').read_text().rsplit(')',1)[1].split()[0]
                if state not in ('Z','X'):break
            except (FileNotFoundError,ProcessLookupError):continue
        else:return True
        remaining=deadline-time.monotonic()
        if remaining<=0:return False
        time.sleep(min(.1,remaining))

def stop_child(child,identity,group=False):
    if child.poll()is not None:return
    def owned():
        try:return process_identity(child.pid)==identity
        except OSError:return False
    try:fd=os.pidfd_open(child.pid)
    except ProcessLookupError:return
    try:
        if not owned():raise ValueError('Login renderer identity changed')
        if group and os.getpgid(child.pid)==os.getsid(child.pid)==child.pid:
            os.killpg(child.pid,signal.SIGTERM)
            if not wait_group_exit(child.pid,fd,STOP_GRACE):
                if not select.select([fd],[],[],0)[0] and not owned():
                    raise ValueError('Greeter compositor identity changed')
                os.killpg(child.pid,signal.SIGKILL)
                if not wait_group_exit(child.pid,fd,STOP_GRACE):
                    raise subprocess.TimeoutExpired(child.args,STOP_GRACE)
            child.wait()
            return
        signal.pidfd_send_signal(fd,signal.SIGTERM)
        try:child.wait(timeout=STOP_GRACE)
        except subprocess.TimeoutExpired:
            if owned():signal.pidfd_send_signal(fd,signal.SIGKILL)
            child.wait(timeout=STOP_GRACE)
    finally:os.close(fd)


def hypr_query(*args,timeout=.4):
    try:
        result=subprocess.run(['hyprctl',*args],capture_output=True,text=True,timeout=timeout,check=True)
        return result.stdout
    except (OSError,subprocess.SubprocessError,UnicodeError):
        return ''


def monitor_states(timeout=.4):
    try:
        rows=json.loads(hypr_query('-j','monitors','all',timeout=timeout))
    except ValueError:return {}
    if not isinstance(rows,list):return {}
    states={}
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('name'),str):continue
        if row.get('disabled') or not row.get('width') or not row.get('height'):
            state='disabled'
        elif not row.get('dpmsStatus',True):state='asleep'
        else:state='on'
        states[row['name']]=state
    return states


def connector_states(drm=Path('/sys/class/drm')):
    """Read kernel connector state without opening a device or changing modes."""
    result={}
    for path in drm.glob('card*-*/status'):
        match=re.fullmatch(r'card[0-9]+-(.+)',path.parent.name)
        if not match:continue
        try:state=path.read_text().strip()
        except OSError:continue
        if state in ('connected','disconnected','unknown'):
            result[match[1]]=state
    return result


def needs_rescan(states,initial,current):
    # A compositor started during DP link training can miss a connector
    # already seen by DRM. Avoid restarting for genuinely unplugged screens.
    return 'on' in states.values() and any(
        state=='missing' and (name in initial or current.get(name)=='connected')
        for name,state in states.items())


def settle_displays(document,timeout=3.0):
    """Run only in the private greeter, before the renderer chooses its span."""
    expected={m['name']:m for m in document.get('monitors',[])
              if isinstance(m.get('name'),str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',m['name'])}
    if not expected:return {}
    start=time.monotonic()
    deadline=start+timeout
    previous=None
    woke=set()
    retried=set()
    while (remaining:=deadline-time.monotonic())>0:
        states=monitor_states(min(.4,remaining))
        current={name:states.get(name,'missing') for name in expected}
        if current!=previous:
            syslog.syslog('Wallpaper Studio: greeter displays '+json.dumps(current,sort_keys=True))
        # Two observations avoid taking a transient one-output layout as final.
        if current==previous and all(state=='on' for state in current.values()):return current
        previous=current
        for name,state in current.items():
            remaining=deadline-time.monotonic()
            if remaining<=0:break
            if state=='asleep' and name not in woke:
                action='wake'
                woke.add(name)
                command='hl.dispatch(hl.dsp.dpms({action="enable",monitor='+json.dumps(name)+'}))'
            elif state!='on' and time.monotonic()-start>=.65 and name not in retried:
                # A saved high refresh mode may not be available at cold boot.
                # Reapply only this connector, preserving position and scale.
                action='preferred mode'
                retried.add(name)
                command=monitor_rule(expected[name],preferred=True)
            else:continue
            reply=hypr_query('eval',command,timeout=min(.4,remaining))
            result='requested' if reply.strip()=='ok' else 'unconfirmed'
            syslog.syslog(f'Wallpaper Studio: greeter {name} {action} {result}')
        interval=.016 if all(state=='on' for state in current.values()) else .12
        time.sleep(max(0,min(interval,deadline-time.monotonic())))
    return previous or {}


def prepare_displays(document,cache):
    panorama=document.get('mode')=='span' and len(document.get('outputs',[]))>1
    retry=os.environ.get('WALLPAPER_STUDIO_RESCAN')=='1'
    # A late panorama output can now attach after readiness.
    states=settle_displays(document,timeout=(.85 if retry else 1.05) if panorama else 3.)
    if 'missing' not in states.values():return True
    kernel=connector_states()
    initial=set(os.environ.get('WALLPAPER_STUDIO_CONNECTED','').split(','))
    observed={name:kernel.get(name,'unavailable') for name in states}
    syslog.syslog('Wallpaper Studio: greeter kernel connectors '+json.dumps(observed,sort_keys=True))
    if panorama and not retry and needs_rescan(states,initial,kernel):
        # No renderer or PAM conversation exists yet. The parent starts one
        # fresh private compositor to obtain a new DRM enumeration.
        (cache/'rescan').touch(mode=0o600)
        syslog.syslog('Wallpaper Studio: greeter requesting one fresh connector scan')
        hypr_query('eval','hl.dispatch(hl.dsp.exit())',timeout=.5)
        return False
    return True


def report_layers(pid):
    # The private compositor and its transient logs disappear after login.
    # Record only connector names, never a screenshot, field value or path.
    try:
        layers=json.loads(hypr_query('-j','layers'))
        names=sorted(name for name,output in layers.items()
                     if any(layer.get('namespace')=='wallpaper-studio-login' and layer.get('pid')==pid
                            for level in output['levels'].values() for layer in level))
        syslog.syslog('Wallpaper Studio: greeter wallpaper layers '+json.dumps(names))
        return set(names)
    except (ValueError,TypeError,KeyError,AttributeError):
        syslog.syslog('Wallpaper Studio: greeter wallpaper layers unavailable')
        return set()


def await_release(child,channel,ready,expected=()):
    """Wait for greetd acknowledgement or renderer exit, without idle polling."""
    fd=os.pidfd_open(child.pid)
    try:
        deadline=time.monotonic()+30
        reported=False
        followups=[]
        while True:
            now=time.monotonic()
            if not reported and ready.exists():
                layers=report_layers(child.pid)
                reported=True
                if expected and set(expected)-layers:followups=[now+1.5,now+4.]
            elif followups and now>=followups[0]:
                followups.pop(0)
                if not set(expected)-report_layers(child.pid):followups.clear()
            remaining=deadline-now
            if not reported and remaining<=0:return False
            timeout=max(0,followups[0]-time.monotonic()) if followups else None
            readable,_,_=select.select([channel,fd],[],[],timeout if reported else min(.04,remaining))
            if readable:
                return channel in readable and channel.recv(1)==b'S'
    except ConnectionError:return False
    finally:os.close(fd)


def inside(bundle):
    runtime=bundle/'runtime';env=os.environ.copy();env['LD_LIBRARY_PATH']=':'.join(str(runtime/p)for p in ['.','lib','deps'])
    state=Path(os.environ.get('WALLPAPER_STUDIO_LOGIN_STATE','/var/lib/wallpaper-studio-login'));env['WALLPAPER_STUDIO_LOGIN_STATE']=str(state)
    cache=Path(os.environ['XDG_RUNTIME_DIR'])/'wallpaper-studio-login';cache.mkdir(mode=0o700,exist_ok=True)
    document=json.loads((bundle/'login.json').read_text())
    if not prepare_displays(document,cache):return 0
    expected=document.get('outputs',[]) if document.get('mode')=='span' else []
    for name in ['login.json','fallback.json']:
        ready=cache/'ready';ready.unlink(missing_ok=True)
        receiver,sender=socket.socketpair()
        with receiver,sender,(cache/'renderer.log').open('w')as log:
            fd=sender.fileno()
            child=subprocess.Popen([str(runtime/'wallpaper-studio'),'--login-greeter',str(bundle/name),'--outputs',str(ready)],
                                   env=env|{'WALLPAPER_STUDIO_RELEASE_FD':str(fd)},pass_fds=(fd,),stdout=log,stderr=log)
            sender.close()
            try:identity=process_identity(child.pid)
            except OSError:
                child.wait();continue
            try:
                if not await_release(child,receiver,ready,expected):continue
                # Publish success before exit can disconnect the Wayland client.
                (cache/'session-started').touch(mode=0o600)
                syslog.syslog('Wallpaper Studio: authenticated, releasing greeter compositor')
                hypr_query('eval','hl.dispatch(hl.dsp.exit())',timeout=.5)
                receiver.close()
                try:child.wait(timeout=.5)
                except subprocess.TimeoutExpired:pass
                return 0
            finally:stop_child(child,identity)
    (cache/'failed').touch(mode=0o600)
    hypr_query('eval','hl.dispatch(hl.dsp.exit())')
    return 1


def wait_for_compositor(child,cache,deadline):
    """Bound startup and teardown while allowing unlimited time for login."""
    fd=os.pidfd_open(child.pid)
    ready=False
    try:
        while child.poll() is None:
            if (cache/'session-started').exists() or (cache/'failed').exists():
                # The exit dispatch can time out or go unanswered. Leave
                # cleanup to the caller's identity-checked process group.
                if not select.select([fd],[],[],EXIT_GRACE)[0]:
                    syslog.syslog('Wallpaper Studio: greeter compositor exit timed out')
                return
            # The fallback renderer can remove the original readiness marker.
            ready=ready or (cache/'ready').exists()
            if not ready:
                if (cache/'rescan').exists():
                    select.select([fd],[],[],2)
                    return
                if time.monotonic()>=deadline:return
            # A normal compositor exit wakes immediately even during idle login.
            if select.select([fd],[],[],1.0 if ready else .1)[0]:return
    finally:os.close(fd)


def main():
    if len(sys.argv)==3 and sys.argv[1]=='--inside':
        try:return inside(Path(sys.argv[2]).resolve())
        except Exception as error:
            # A failed fallback spawn may leave a ready compositor with no UI.
            # Never log authentication data or undo an acknowledged login.
            syslog.syslog('Wallpaper Studio: greeter failed ('+type(error).__name__+')')
            cache=Path(os.environ['XDG_RUNTIME_DIR'])/'wallpaper-studio-login'
            started=(cache/'session-started').exists()
            try:
                if not started:(cache/'failed').touch(mode=0o600)
            finally:hypr_query('eval','hl.dispatch(hl.dsp.exit())',timeout=.5)
            return 0 if started else 1
    if len(sys.argv)!=2 or not os.getenv('GREETD_SOCK'):raise ValueError('This session must be launched by greetd')
    bundle=Path(sys.argv[1]).resolve();state=Path('/var/lib/wallpaper-studio-login')
    with tempfile.TemporaryDirectory(prefix='wallpaper-studio-greeter-',dir=os.environ['XDG_RUNTIME_DIR'])as directory:
        work=Path(directory);config=work/'hyprland.lua'
        # Installed bundle paths contain only a fixed prefix and a numeric release identifier.
        command='/usr/bin/python3 -I '+str(bundle/'runtime/login_session.py')+' --inside '+str(bundle)
        config.write_text(compositor_config(bundle,command))
        env=greeter_environment(work,state)
        cache=Path(os.environ['XDG_RUNTIME_DIR'])/'wallpaper-studio-login';cache.mkdir(mode=0o700,exist_ok=True)
        for name in ['session-started','failed','ready','rescan']:(cache/name).unlink(missing_ok=True)
        env['WALLPAPER_STUDIO_CONNECTED']=','.join(n for n,v in connector_states().items() if v=='connected')
        deadline=time.monotonic()+75
        for attempt in range(2):
            env['WALLPAPER_STUDIO_RESCAN']=str(attempt)
            with(cache/'compositor.log').open('a' if attempt else 'w')as log:
                child=subprocess.Popen(compositor_command(work,config),env=env,stdout=log,stderr=log,start_new_session=True)
                try:identity=process_identity(child.pid)
                except OSError:identity=None
                if identity:
                    try:wait_for_compositor(child,cache,deadline)
                    finally:stop_child(child,identity,group=True)
            if not (cache/'rescan').exists() or any((cache/n).exists() for n in ('ready','failed','session-started')):break
            (cache/'rescan').unlink()
        marker=cache/'session-started'
        if marker.exists():
            marker.unlink()
            syslog.syslog('Wallpaper Studio: greeter released, starting desktop session')
            return 0
    # If graphics cannot start, keep login possible on the allocated VT.
    os.execvp('agreety',['agreety','--cmd','/usr/bin/start-hyprland'])

if __name__=='__main__':sys.exit(main())
