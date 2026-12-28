# <img src="assets/wallpaper-studio.svg" width="36" alt=""> Wallpaper Studio

Wallpaper Studio lets you use animated wallpapers on **Hyprland**. Your own videos,
GIFs and photos go in the same library as your Wallpaper Engine collection.
If you have two monitors, you can leave a photo on one and play a video on the other.

The carousel works a bit like Alt+Tab for wallpapers. Star the ones you like
and you can flip through them without opening the library.

[**Download the Arch Linux beta**](#download-and-install) · [User guide](docs/USER_GUIDE.md) · [Known issues](docs/STATUS.md#known-issues-and-limits)

![Wallpaper Studio in Studio view, with the library on the left and a sunset over a lake on the right](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.7/Wallpaper-Studio-Library.png)

*Studio view with the 2077 theme. The landscapes in these screenshots are examples.
You’ll start with your own collection.*

## Download and install

I test Wallpaper Studio on **Arch Linux x86_64 with Hyprland**. The
[0.34.0-beta.7 release](https://github.com/scolapvsta/WallpaperStudio/releases/tag/v0.34.0-beta.7)
needs Python 3 and glibc 2.44 or newer.

To update, close the library window and download a fresh copy of the installer.
You can leave your current wallpaper running.
[Read how the upgrade keeps your collection](docs/BETA.md#updates-and-rollback).

Download [Install-Wallpaper-Studio.sh](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.7/Install-Wallpaper-Studio.sh)
and run it from your download folder **without sudo**.

```sh
sh Install-Wallpaper-Studio.sh
```

The script downloads the installer, checks its SHA-256 checksum and installs
Wallpaper Studio in your home directory. It asks before installing system packages.

For a manual install, get the [.run file](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.7/Wallpaper-Studio-0.34.0-beta.7-Arch-x86_64.run)
and [SHA256SUMS](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.7/SHA256SUMS).
The [install guide](docs/BETA.md#manual-download) covers verification, updates,
rollback and removal.

## Do I need Wallpaper Engine?

**For your own files, no.** Skip Steam support during setup, open Wallpaper Studio
and drag a video or image into the library. Click its cover to put it on your
desktop. You can close the window and the wallpaper will keep playing.

**For Steam Workshop, yes.** You need to own Wallpaper Engine. Choose the
Steamworks download during setup and keep Steam running while you
[browse the Workshop](docs/USER_GUIDE.md#workshop). Downloaded standalone
videos can play without a local Wallpaper Engine installation. Install it
through Steam for scenes, web projects and presets.

Workshop browsing shows only items rated **Everyone** without conflicting
warnings by default. Change this in **Settings → Workshop → Mature Content**.
[How the filter works](docs/USER_GUIDE.md#workshop).

Some scenes use effects the Linux renderer can’t reproduce. The cover you see
in the library is a thumbnail, so a project can look fine there and still fail
when you apply it.

## Switching wallpapers

Star a few covers and set a shortcut under **Carousel → Shortcut**.
I use <kbd>Super</kbd> + <kbd>Tab</kbd>. Hold Super and tap Tab to browse,
then let go to apply your pick. Press Esc to keep the current wallpaper.

<p align="center">
  <img src="https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.7/Wallpaper-Studio-Wave.png" width="620" alt="The Wave carousel with the selected wallpaper raised above the other favorites">
</p>

The layout above is **Wave**. You can also choose Grid, River or Vertical.
If holding a key gets awkward,
[keep the carousel open](docs/USER_GUIDE.md#carousel-and-shortcuts)
and pick a wallpaper with the mouse.

If you’d rather see a larger preview before changing the desktop, go to
**Settings → Appearance → Library view** and choose **Cinema**. Pick a
[monitor](docs/USER_GUIDE.md#library-and-displays) and press Enter when you’re ready.

![Cinema view with a wide preview above the other wallpapers in the library](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.7/Wallpaper-Studio-Cinema.png)

To get the same wallpapers back after a reboot, turn on **Settings → General →
Restore wallpaper at sign-in**. This works with your existing login screen.

> [!WARNING]
> The optional **login screen** is a separate, experimental feature. It’s off
> by default. A reported Hyprland crash after authentication is still unresolved.
> Read the [recovery instructions](docs/LOGIN_SCREEN.md#recovery-and-removal)
> before enabling it.

## Helping out

I could use a hand testing Wave on monitors with different refresh rates.
If it stutters, please mention both refresh rates and which screen the
carousel was on.

[Report a bug](https://github.com/scolapvsta/WallpaperStudio/issues/new?template=beta-bug.yml)
or [suggest a change](https://github.com/scolapvsta/WallpaperStudio/issues/new?template=feature.yml).
For a broken Workshop wallpaper, the public item ID is usually the most useful
thing you can send. Please [report security issues privately](SECURITY.md#report-privately).

## Build from source

The [full source archive](https://github.com/scolapvsta/WallpaperStudio/releases/download/v0.34.0-beta.7/Wallpaper-Studio-0.34.0-beta.7-source.tar.xz)
includes the pinned submodules. GitHub’s automatic archives leave them out.

If you built the previous version, start with a fresh recursive clone or the
full source archive. The engine and raylib patches now use the Studio identifiers.
Keep your previous checkout if it contains local edits.

<details>
<summary>Build the latest code on Arch Linux</summary>

```sh
sudo pacman -S --needed base-devel cmake ninja git python pkgconf curl \
  freetype2 pango fontconfig sdl2-compat ffmpeg mpv glm glew glfw freeglut \
  libjpeg-turbo libxkbcommon lz4 libpulse wayland wayland-protocols libx11 \
  libxrandr libxcomposite libxdamage libxfixes nss at-spi2-core libcups \
  alsa-lib python-pillow dbus libnotify zenity ttf-dejavu noto-fonts noto-fonts-cjk

git clone --recurse-submodules https://github.com/scolapvsta/WallpaperStudio.git
cd WallpaperStudio
./scripts/build.sh
python3 scripts/install.py
```

The first build downloads a pinned copy of Chromium Embedded Framework.
See [Contributing](CONTRIBUTING.md) for the test suite and
[Architecture](docs/ARCHITECTURE.md) for how the app fits together.

</details>

## About the project

I vibe-coded Wallpaper Studio with Codex. The carousel grew out of
[Hellpaper](https://github.com/Belial02/hellpaper), and
[linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine)
renders the wallpapers. The interface uses raylib.

Wallpaper Studio is [GPL-3.0](LICENSE) and independent of Valve and the Wallpaper
Engine developers. Wallpaper Engine and Workshop assets belong to their
respective owners. See [third-party credits and licenses](THIRD_PARTY.md).
