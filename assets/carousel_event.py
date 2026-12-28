"""Deliver repeat/release events to an existing host without loading the renderer.

The installed launcher falls back to the application for every other case.
The host and all writers serialize on events.lock, including during shutdown.
"""
import fcntl
import json
import os
import sys
import tempfile


def deliver(epoch, session, steps, action):
    if (action not in ('step', 'commit') or not session.isascii() or not session.isdecimal()
            or not steps.isascii() or not steps.isdecimal() or not 1 <= int(steps) <= 1000000):
        return False
    state = os.environ.get('XDG_STATE_HOME', os.path.expanduser('~/.local/state'))
    directory = os.path.join(state, 'wallpaper-studio', 'popup')
    path = os.path.join(directory, 'event.json')
    with open(os.path.join(directory, 'events.lock'), 'a') as events, \
            open(os.path.join(directory, 'instance.lock'), 'r') as host:
        fcntl.flock(events, fcntl.LOCK_EX)
        try:
            fcntl.flock(host, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return False  # The application must claim and open a new popup.
        except BlockingIOError:
            pass
        with open(path, encoding='utf-8') as stream:
            current = json.load(stream)
        if (current.get('epoch') != epoch or current.get('session') != int(session)
                or current.get('done', True)):
            return False
        # Same-session subset of mergePopupEvent. Late steps cannot undo release.
        current['steps'] = max(current['steps'], int(steps))
        current['commit'] = current['commit'] or action == 'commit'
        with tempfile.NamedTemporaryFile(mode='w', dir=directory, delete=False) as tmp:
            try:
                json.dump(current, tmp)
                tmp.flush()
                os.replace(tmp.name, path)
            except BaseException:
                os.unlink(tmp.name)
                raise
        return True


if __name__ == '__main__':
    try:
        sys.exit(0 if deliver(*sys.argv[1:]) else 1)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        sys.exit(1)
