<p align="center">
  <img src="assets/wallpaper-lab.svg" width="82" height="82" alt="">
</p>
<h1 align="center">Wallpaper Lab</h1>

I use <kbd>Super</kbd> + <kbd>Tab</kbd> to switch animated wallpapers on Hyprland.
I hold Super, tap Tab until I see one I like, then let go. You can mix local videos,
images and Steam Workshop projects in the same carousel.

For a while I was stuck with Ctrl+Tab because the app couldn’t record Super.
That’s why there’s a little **Super** button in the shortcut recorder.

I vibe-coded Wallpaper Lab with Codex and tested it on my Arch desktop.
The carousel started with [Hellpaper](https://github.com/Belial02/hellpaper)
and [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine)
does the rendering.

<p align="center">
  <strong><a href="#download-and-install">Install the beta</a></strong> ·
  <a href="https://github.com/scolapvsta/WallpaperLab/releases/tag/v0.34.0-beta.3">Release notes for 0.34.0-beta.3</a> ·
  <a href="docs/USER_GUIDE.md">User guide</a> ·
  <a href="#report-a-bug">Report a bug</a>
</p>

<p align="center">
  <img src="https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-Wave.png" width="620" alt="Wave switcher with five favorites and the selected cover raised in the center">
</p>

## Download and install

**0.34.0-beta.3** is an open beta for **Arch Linux x86_64 with Hyprland**.
You’ll need Python 3 and glibc 2.44 or newer. Other compositors are unverified.
There’s no Windows or macOS build.

Download [**Install-Wallpaper-Lab.sh**](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Install-Wallpaper-Lab.sh),
open a terminal in your download folder and run this as your regular user, without `sudo`.

```sh
sh Install-Wallpaper-Lab.sh
```

The script downloads the installer and checks its SHA-256 checksum. The app
goes in your home directory. If any system packages are missing, you’ll get
a chance to review them first. You can skip Steam support and add it later.

<details>
<summary><strong>Download the .run file and check it by hand</strong></summary>

Save the [Arch installer](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-0.34.0-beta.3-Arch-x86_64.run)
and [SHA256SUMS](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/SHA256SUMS)
in the same directory. Run the following there.

```sh
grep -F '  Wallpaper-Lab-0.34.0-beta.3-Arch-x86_64.run' SHA256SUMS | sha256sum --check - &&
  bash Wallpaper-Lab-0.34.0-beta.3-Arch-x86_64.run
```

Checksums detect corrupted downloads. Get both files from the official release.

</details>

Already installed? Close the library window and run the new installer.
It keeps your preferences and the previous runtime. Keep your old installer
handy too. [Roll back](docs/BETA.md#updates-and-rollback) ·
[Uninstall](docs/BETA.md#verify-or-uninstall) · [Troubleshooting](docs/BETA.md#troubleshooting-and-feedback)

## Your first wallpaper

Open **Wallpaper Lab** and drag a few images, GIFs or videos into the library.
You can do this without Steam. In the default Classic view, clicking a cover
applies it right away. Closing the window leaves the wallpaper running.

Star a few covers, then open **Carousel → Shortcut** and pick a key combination.
If Hyprland grabs Super first, click **Super** in the recorder and press Tab.
Press Esc to back out. You can [preview all four layouts](docs/USER_GUIDE.md#carousel-and-shortcuts)
with the eye button. The one above is Wave.

![Studio library in the 2077 theme, with a list of wallpapers beside a mountain lake preview](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-Studio.png)

*Studio with the 2077 theme. I used demo images for these screenshots.
They aren’t part of the download.*

If you’d rather look around before changing your desktop, try **Settings →
Appearance → Library view**. In Studio, Gallery and Cinema you can select a
cover, pick a monitor and hit **Enter** when you’re ready. Cinema looks like this.

![Cinema view with a large preview above two rows of landscape thumbnails](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-Cinema.png)

<details>
<summary>A few settings worth knowing about</summary>

- [Appearance](docs/THEMES.md) has the themes, palettes and fonts. You can also [change the language](docs/USER_GUIDE.md#interface-language-and-diagnostics).
- [Display controls](docs/USER_GUIDE.md#monitor-selection-zoom-and-stopping) let you put a different wallpaper on each monitor, mirror one or span it across screens.
- In [Playback](docs/USER_GUIDE.md#session-start-and-resource-settings) you can cap FPS, lower the internal resolution and pause covered wallpapers.
- To bring your wallpaper back after a reboot, enable **Settings → General → Restore wallpaper at sign-in**. That works with your existing login screen.
- If you already use [Caelestia](docs/USER_GUIDE.md#optional-caelestia-integration) or [awww](docs/USER_GUIDE.md#local-image-backend-awww), you can keep using them.
- **Ctrl+L** searches the library. **Ctrl+F** searches Settings.

</details>

## Steam Workshop

For [Workshop](docs/USER_GUIDE.md#workshop) you’ll need to own **Wallpaper Engine**,
install it through Steam and keep Steam running. Choose the optional Steamworks
download when you install Wallpaper Lab.

A thumbnail can look fine even when the scene won’t play. Some projects use
[features the renderer doesn’t support](docs/STATUS.md#known-issues-and-limits).
For web wallpapers, check [playback permissions](docs/USER_GUIDE.md#playback-permissions)
if a project needs network access or audio input.

## Native login screen

> [!WARNING]
> I’d leave this off for now. There’s an unresolved Hyprland/Aquamarine crash
> during login handoff. Read the [recovery guide](docs/LOGIN_SCREEN.md)
> before changing your system login.

You can try the editor under **Settings → Integrations** with dummy text.
Installing Wallpaper Lab leaves your login screen alone. **Apply at next boot**
requires the [trusted login component](docs/LOGIN_SCREEN.md#install-the-trusted-login-component)
and administrator approval.

## Report a bug

I’d especially like to hear from people using two monitors with different
refresh rates. If the covers overlap or jump when you scroll through Wave,
let me know which screen you were on and how fast you were scrolling.

[Open a bug report](https://github.com/scolapvsta/WallpaperLab/issues/new?template=beta-bug.yml)
with your app version, compositor, GPU and driver. For a broken Workshop scene,
a public item ID helps. Please remove personal paths and account details from
logs and keep private wallpapers out of reports.

[Suggest a feature](https://github.com/scolapvsta/WallpaperLab/issues/new?template=feature.yml)
· [Report a vulnerability privately](SECURITY.md#report-privately)

## Build from source

For the exact code behind this release, download the [complete beta source archive](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-0.34.0-beta.3-source.tar.xz)
with its pinned dependencies. GitHub’s automatic archives leave out the
submodules. To work on the latest code, use Git instead.

<details>
<summary><strong>Arch Linux build commands</strong></summary>

```sh
sudo pacman -S --needed base-devel cmake ninja git python pkgconf curl freetype2 pango fontconfig sdl2-compat ffmpeg mpv glm glew glfw freeglut libjpeg-turbo libxkbcommon lz4 libpulse wayland wayland-protocols libx11 libxrandr libxcomposite libxdamage libxfixes nss at-spi2-core libcups alsa-lib python-pillow dbus
git clone --recurse-submodules https://github.com/scolapvsta/WallpaperLab.git
cd WallpaperLab
./scripts/build.sh
python3 scripts/install.py
```

System login also needs `greetd`, `greetd-agreety`,
Hyprland with Lua configuration support, D-Bus and polkit. Its editor and preview
work without greetd. See [native login setup](docs/LOGIN_SCREEN.md).

The developer installer puts each build in
`$XDG_DATA_HOME/wallpaper-lab/releases/`. For a fresh build, the engine downloads
its SHA-256-pinned CEF 156 Linux x86_64 distribution. System GPU
libraries remain supplied by Arch and your driver. See [release tooling](docs/RELEASING.md) to build the installer.

</details>

[Contribute](CONTRIBUTING.md) · [Architecture](docs/ARCHITECTURE.md) ·
[CI checks](https://github.com/scolapvsta/WallpaperLab/actions/workflows/ci.yml) ·
[Test results](tests/RESULTS.md) · [Roadmap](docs/ROADMAP.md) ·
[Development history](docs/HISTORY.md) · [Windows port notes](docs/WINDOWS_PORT.md)

## License and credits

Wallpaper Lab is [GPL-3.0](LICENSE). It combines the selector derived from
[Hellpaper](https://github.com/Belial02/hellpaper) with
[linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine),
raylib and Chromium Embedded Framework. See [third-party licenses](THIRD_PARTY.md).

Wallpaper Lab is independent of Valve and the Wallpaper Engine authors.
Wallpaper Engine and Workshop assets belong to their respective owners.
