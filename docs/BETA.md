# Install Wallpaper Studio on Arch Linux

[**0.34.0-beta.6**](https://github.com/scolapvsta/WallpaperStudio/releases/tag/v0.34.0-beta.6) is an open beta for **Arch Linux x86_64 with Hyprland**.
If you saved the install script from an earlier release, download it again.
Each copy installs the version it shipped with. Close the library window
before updating. You can leave your wallpaper running.

Use an up-to-date system with **glibc 2.44 or newer**. Local media works without
Steam. A fresh install leaves startup, global shortcuts and system login disabled.

[Install](#install) · [Update or roll back](#updates-and-rollback) ·
[Verify or uninstall](#verify-or-uninstall) · [Troubleshooting](#troubleshooting-and-feedback) ·
[Known issues](STATUS.md#known-issues-and-limits)

## Install

Download [Install-Wallpaper-Studio.sh](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.6/Install-Wallpaper-Studio.sh).
Open a terminal in the download directory and run the helper as your **regular user**.

```sh
sh Install-Wallpaper-Studio.sh
```

The helper needs Bash, curl, awk and sha256sum. It downloads the versioned
installer and checks it against the release checksum before running it.

### Manual download

If you want to keep a copy for later, save the
[installer](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.6/Wallpaper-Studio-0.34.0-beta.6-Arch-x86_64.run)
and [SHA256SUMS](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.6/SHA256SUMS)
in the same directory. Check the installer and run it only if the check passes.

```sh
grep -F '  Wallpaper-Studio-0.34.0-beta.6-Arch-x86_64.run' SHA256SUMS | sha256sum --check - &&
  bash Wallpaper-Studio-0.34.0-beta.6-Arch-x86_64.run
```

Use the official release for both files. A matching checksum detects corruption.
It cannot establish the identity of the publisher.

### During setup

The installer asks before installing missing Arch packages through sudo/pacman.
It does not perform an unattended system upgrade.
It offers to prepare Workshop support by downloading the separate Valve runtime
from the pinned steamworks.js package; both archive and library hashes are
checked, and no npm/JavaScript code is executed. Internet is needed for missing
packages and this optional download. This is a third-party Valve component with
its own terms, not an app source dependency covered by GPL.

Open **Wallpaper Studio** from your applications menu. The launcher is
`~/.local/bin/wallpaper-studio`; use that absolute path if `.local/bin` is not on PATH.
The installer writes the full path of the Studio SVG into the application
menu entry when creating or updating a managed installation. This also applies to the **Super**
launcher in Caelestia. No manual icon edit or desktop shortcut is required.

Full desktop operation is verified on Hyprland. The installer warns on other
desktops. It does not install a compositor.

For Workshop, open Steam and sign in with an account that owns Wallpaper
Engine. Install Wallpaper Engine through Steam for scenes, web projects and
presets. Standalone videos in the library can play without its shared assets. The
Steam runtime alone does not grant access to the game or its Workshop content.
An existing native Steam install is recommended for this release; Flatpak Steam
catalog paths are detected, but native Steam API connectivity under Flatpak has
not been certified.

## After installation

Drag an image or video into the library and choose a display. See the
[library guide](USER_GUIDE.md#library-and-displays) for how each view applies a wallpaper.

With startup enabled, the app restores a frame per connected output in Single,
Mirror and Span without requiring a desktop shell integration. An existing
unmodified Wallpaper Studio background entry using `--restore` is backed up and
migrated. Edited startup files remain user-controlled. See the
[session guide](USER_GUIDE.md#session-start-and-resource-settings) for file locations
and recovery. A fresh installation leaves startup disabled.

The optional [login editor](LOGIN_SCREEN.md) is in **Settings → Integrations**.
Installing greetd and publishing a system login screen are separate actions.
Review recovery instructions first. The login handoff is experimental.

### Resource use

Open **Settings → General** for optional wallpaper-only startup and the
lightweight selector. Use **Settings → Playback** for internal resolution
and GPU power saving. Reapply the wallpaper to change renderer settings.
[Session and quality guide](USER_GUIDE.md#session-start-and-resource-settings)
covers compatibility, defaults and trade-offs.

The installer streams the payload during verification and extraction. By
default it installs Chromium's US English fallback and matching system language
packs. Add `--all-cef-locales` if this installation serves multiple browser
locales. All Wallpaper Studio translations remain available in either case.
Chromium remains a required library for the integrated web renderer. Its complete
third-party notices are in `licenses/CEF-CREDITS.html.gz` (read with `zcat`).

The selector opens while missing video dimensions are read in the background.
Subsequent scans reuse the dimensions
of files whose size and modification time match. The Workshop preview cache
targets 32 MiB plus any excess needed by the displayed result page. Native
login stills target 24 MiB. Both contain regenerable previews only.

## Updates and rollback

### Moving from Wallpaper Lab

Close the old library window, leave the wallpaper running and use the new
installer. A recognized installation keeps the original files in place.
Studio links its configuration, state, imported media, backgrounds and
integration folders to the existing directories so saved absolute paths stay
valid. **Keep the old data directories.** If the two profiles conflict, the
installer stops. Back up both before resolving the conflict. If the previous
launcher and receipt are missing, automatic migration is unavailable.

The old command becomes an alias for `wallpaper-studio`. The installer replaces
the managed menu entry and icon. It backs up and updates matching startup
entries and active, unmodified Hyprland shortcuts. It leaves edited files
alone. Check custom window rules for the new `wallpaper-studio` class and
`Wallpaper Studio Carousel` title. Environment overrides use `WALLPAPER_STUDIO_`.

An existing system login stays separate. Use the
[recovery procedure](LOGIN_SCREEN.md#recovery-and-removal) before deploying
a new Studio login over a previous installation.

### Updating Studio

Keep mpv, GLFW, GLEW and FFmpeg managed by Arch. Copying their libraries
into the app or login bundle can break both after a system upgrade. After
a full Arch update, run `wallpaper-studio --version` before signing out.
If it reports a missing library, check the latest installer with `--check`.
A change to a library required directly by the engine can require a newer
build. Never substitute a different library version by renaming it.

The official beta.6 installer already uses the system packages. Source
installers after beta.6 also prefer system libraries when checking an older
private build that bundled `libmpv.so.2`. This lets the installer identify
existing renderers without changing the old files.

Run the selected beta installer in the same way. Installers replace the runtime
only after validation; they do not compare versions numerically. Moving from a
legacy 1.x/2.x installation to the current beta preserves configuration,
wallpapers and personal login presets.
A previously published system login bundle is separate. Provision the matching
[administrative helper](LOGIN_SCREEN.md#install-the-trusted-login-component) before using **Apply at next boot**
to update that bundle after checking the new runtime in Live preview.

Both installers stage new runtimes under
`$XDG_DATA_HOME/wallpaper-studio/releases/` (default data root `~/.local/share`).
The developer installer marks its releases separately. They share an installer
lock, a launcher and the active receipt in `wallpaper-studio/installation.json`.
An unknown or modified launcher stops the operation before execution. The
installer keeps customized menu entries and icons.

Close old selector windows before an upgrade. If a wallpaper is active, the
installer checks the replacement on each recorded output before retiring the
previous native or awww process. It checks PID, start time, executable and
command role. A failed replacement restores previous settings and running
state. Runtime directories are retained. The installer saves previous managed
files, settings and state under `wallpaper-studio/installer-backups/`.

Upgrades preserve the startup preference and shortcuts. An existing managed
startup opt-in gains the Hyprland user target hook described in the
[user guide](USER_GUIDE.md#session-start-and-resource-settings).

For an update between Studio builds, stop the renderer with
`~/.local/bin/wallpaper-studio --stop` before restoring a matching backed-up
`launcher` (mode 0755) and `installation.json` (mode 0600). Check the referenced
runtime still exists and use `~/.local/bin/wallpaper-studio --restore`.
Never copy an old PID record into the live state directory.

For the first upgrade across names, the backup contains the previous
`wallpaper-lab` launcher and, for receipt-based installs, `previous-installation.json`.
To go back, disable managed startup and shortcuts from Studio, uninstall Studio
and run the [previous installer](https://github.com/scolapvsta/WallpaperStudio/releases/tag/v0.34.0-beta.5).
Re-enable any wanted bindings there. Keep both data directories.

## Verify or uninstall

**Check the installer.** Use the [manual download](#manual-download) files.
The following verifies the embedded payload, dependencies and CLI without
replacing the installation or downloading Steamworks.

```sh
bash Wallpaper-Studio-0.34.0-beta.6-Arch-x86_64.run --check
```

**Remove the beta.** First disable any startup hooks, shortcuts or integrations
you no longer want. If you deployed system login, follow the
[recovery instructions](LOGIN_SCREEN.md#recovery-and-removal) before removing the app.
Run this only when you are ready to uninstall.

```sh
bash Wallpaper-Studio-0.34.0-beta.6-Arch-x86_64.run --uninstall
```

This stops the current Wallpaper Studio renderer and removes the matching beta
launcher and unchanged menu resources. A developer installation or a mismatched
receipt stops removal. Preferences, imported wallpapers, backups, startup hooks,
shortcuts and any separate login deployment remain in place.

Other flags: `--no-launch`, `--skip-steam`, `--yes` (accept installer prompts;
pacman may still request authentication/confirmation). Dependencies remain normal
system packages. The installer intentionally does not remove them on uninstall.

## Troubleshooting and feedback

- **Library/GLIBC symbol missing:** update Arch fully, install the dependency list
  printed by the installer, then retry. Do not partially upgrade glibc alone.
  This rolling-release binary may require a rebuilt release after future SONAME
  changes; an AppImage-like compatibility promise is not made.
- **Workshop unavailable** — Check that Steam is open and the account owns
  Wallpaper Engine. If Steamworks is missing, rerun the installer without
  `--skip-steam`.
- **UI does not open:** launch from a terminal. Installer launch output is saved
  in `$XDG_STATE_HOME/wallpaper-studio/beta-launch.log` (default `~/.local/state`).
- **Background not supported:** report its public Workshop ID and project type.
  Not all scene/SceneScript features from Windows Wallpaper Engine are supported.
- **Other desktop:** include compositor/version; Hyprland is the tested baseline.

Use the [beta bug form](https://github.com/scolapvsta/WallpaperStudio/issues/new?template=beta-bug.yml). Include app/compositor/GPU versions and
reproduction steps, and review any logs before sharing. Reports are manual;
no telemetry or automatic log upload is added by the installer.

## Release links and history

Check the exact version on the release page. GitHub's `/releases/latest`
endpoint is for stable releases and does not select this beta. The downloadable
helper is pinned to the release beside it and checks the matching checksum.
Old tags/assets remain available for traceability, including the former `v1.0.0`
experimental snapshot; their version strings are historical, not a stability claim.
