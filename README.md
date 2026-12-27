<p align="center">
  <img src="assets/wallpaper-lab.svg" width="82" height="82" alt="">
</p>
<h1 align="center">Wallpaper Lab</h1>
<p align="center">
  Animated wallpapers for <strong>Hyprland on Arch Linux x86_64</strong>.<br>
  Bring your own images, GIFs and videos, or browse Steam Workshop.<br>
  Give each display its own wallpaper and switch favorites from the keyboard.
</p>
<p align="center">
  <strong><a href="#download-and-install">Install the beta</a></strong> ·
  <a href="https://github.com/scolapvsta/WallpaperLab/releases/tag/v0.34.0-beta.3">What’s new in 0.34.0-beta.3</a> ·
  <a href="docs/USER_GUIDE.md">User guide</a> ·
  <a href="#report-a-bug">Report a bug</a>
</p>

![Studio library in the 2077 theme, with a list of wallpapers beside a mountain lake preview](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-Studio.png)

<p align="center"><em>Studio view with the 2077 theme. The demo artwork in these screenshots is not bundled with the app.</em></p>

## Download and install

**Open beta · Arch Linux x86_64 · Hyprland · glibc 2.44 or newer**

1. Download [**Install-Wallpaper-Lab.sh**](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Install-Wallpaper-Lab.sh).
2. Open a terminal in the download folder. Run this as your **regular desktop user**, without `sudo`.

   ```sh
   sh Install-Wallpaper-Lab.sh
   ```

3. Review the setup prompts, then open **Wallpaper Lab** from your app menu.

The helper downloads this beta, verifies its SHA-256 checksum and starts the
guided installer. Setup installs the app in your home directory and asks before
installing missing system packages. You can skip Steam support and add it later.

<details>
<summary><strong>Prefer to download and verify the installer yourself?</strong></summary>

Save the [Arch installer](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-0.34.0-beta.3-Arch-x86_64.run)
and [SHA256SUMS](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/SHA256SUMS)
in the same directory. Run the following there.

```sh
grep -F '  Wallpaper-Lab-0.34.0-beta.3-Arch-x86_64.run' SHA256SUMS | sha256sum --check - &&
  bash Wallpaper-Lab-0.34.0-beta.3-Arch-x86_64.run
```

Checksums detect corrupted downloads. Get both files from the official release.

</details>

**Already using Wallpaper Lab?** Close the library window and run the new installer.
Your preferences and previous runtime stay on disk. Keep the previous installer
until you’ve tested the update. [Update or roll back](docs/BETA.md#updates-and-rollback)
· [Uninstall](docs/BETA.md#verify-or-uninstall) · [Troubleshooting](docs/BETA.md#troubleshooting-and-feedback)

## Set your first wallpaper

1. **Add a file.** Drag an image, GIF or video into **Library** or choose **Import files**. Your original stays where it is. Local media works without Steam.
2. **Choose a screen.** Use the monitor button to pick a display, mirror the wallpaper or span it across screens.
3. **Apply it.** In Classic, click a cover. In Gallery, Cinema and Studio, select a cover and press **Enter** or **Apply**. Close the library and the wallpaper keeps playing.

Want your wallpaper back after a restart? Enable **Settings → General → Restore wallpaper at sign-in**.
You can leave the login screen unchanged.

### Switch favorites with the keyboard

Star a few covers, open **Carousel** and choose **Shortcut**. To record
<kbd>Super</kbd> + <kbd>Tab</kbd> when your desktop captures Super, click
**Super** in the recorder and press <kbd>Tab</kbd>. By default, hold the
modifier and tap Tab to browse. Release to apply or press <kbd>Esc</kbd> to cancel.

<p align="center">
  <img src="https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-Wave.png" width="620" alt="Wave switcher with five favorites and the selected cover raised in the center">
</p>

Choose **Grid**, **River**, **Vertical** or **Wave**. Use the eye button to preview
the animation before changing your shortcut. [Carousel controls and transitions](docs/USER_GUIDE.md#carousel-and-shortcuts)

### Make it yours

Change **Settings → Appearance → Library view** at any time. Choose **Classic**
for one-click changes, **Gallery** for a grid, **Cinema** for a wide preview or
**Studio** for side-by-side browsing.

![Cinema view with a large preview above two rows of landscape thumbnails](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-Cinema.png)

| I want to… | Where to start |
| --- | --- |
| Change colors, fonts or language | [Appearance](docs/THEMES.md) has four themes and 38 palettes. The interface supports [22 languages](docs/USER_GUIDE.md#interface-language-and-diagnostics). |
| Find a wallpaper or setting | Use **Ctrl+L** in the library or **Ctrl+F** in Settings. **Ctrl+Z** undoes a recent favorite, order or view change while its confirmation is visible. |
| Reduce GPU usage | [Playback](docs/USER_GUIDE.md#session-start-and-resource-settings) lets you cap FPS, reduce internal resolution or pause covered wallpapers. |
| Adjust a second monitor | [Display controls](docs/USER_GUIDE.md#monitor-selection-zoom-and-stopping) let you choose an output, position and zoom. |
| Control access to network, media and audio | Review [playback permissions](docs/USER_GUIDE.md#playback-permissions) before opening downloaded projects. |
| Match the desktop shell | Set up [Caelestia colors](docs/USER_GUIDE.md#optional-caelestia-integration) or use [awww](docs/USER_GUIDE.md#local-image-backend-awww) for local images and GIFs. Both are optional. |

## Steam Workshop

Install **Wallpaper Engine** through Steam, sign in with the account that owns
it and keep Steam running. Choose the optional Steamworks download during setup.
Then open [Workshop](docs/USER_GUIDE.md#workshop) to search and download projects.

Covers are thumbnails. Full playback depends on the features each scene, video
or web project uses. The [compatibility notes](docs/STATUS.md#known-issues-and-limits)
cover project restrictions and display limits. This build targets Arch Linux
x86_64 with Hyprland. Other compositors are unverified. Windows and macOS are unsupported.

## Native login screen

> [!WARNING]
> **Experimental and off by default.** A Hyprland/Aquamarine crash during login
> handoff remains unresolved. Read the [setup and recovery guide](docs/LOGIN_SCREEN.md)
> before changing your system login.

Enable the editor in **Settings → Integrations** to try [Astronaut presets](docs/ASTRONAUT_PRESETS.md)
and arrange the clock, date and sign-in form. **Live preview** uses test input.
**Apply at next boot** is a separate administrator action that requires the
[trusted login component](docs/LOGIN_SCREEN.md#install-the-trusted-login-component).

## Report a bug

[**File a beta bug**](https://github.com/scolapvsta/WallpaperLab/issues/new?template=beta-bug.yml)
· [Suggest a feature](https://github.com/scolapvsta/WallpaperLab/issues/new?template=feature.yml)
· [Report a vulnerability privately](SECURITY.md#report-privately)

Include the app version, compositor, GPU and driver, what you tried and what
happened. A public Workshop ID helps reproduce playback issues. Remove personal
paths and account details from logs. Keep private wallpapers out of reports.

## Build from source

Start with the [complete beta source archive](https://github.com/scolapvsta/WallpaperLab/releases/download/v0.34.0-beta.3/Wallpaper-Lab-0.34.0-beta.3-source.tar.xz)
for the pinned dependencies. GitHub’s automatic source archives omit submodule
contents. For development, clone the repository with its submodules.

<details>
<summary><strong>Arch Linux build commands</strong></summary>

```sh
sudo pacman -S --needed base-devel cmake ninja git python pkgconf curl freetype2 pango fontconfig sdl2-compat ffmpeg mpv glm glew glfw freeglut libjpeg-turbo libxkbcommon lz4 libpulse wayland wayland-protocols libx11 libxrandr libxcomposite libxdamage libxfixes nss at-spi2-core libcups alsa-lib python-pillow dbus
git clone --recurse-submodules https://github.com/scolapvsta/WallpaperLab.git
cd WallpaperLab
./scripts/build.sh
python3 scripts/install.py
```

The optional system login feature additionally requires `greetd`, `greetd-agreety`,
Hyprland with Lua configuration support, D-Bus and polkit. Its editor and preview
work without greetd. See [native login setup](docs/LOGIN_SCREEN.md).

The developer installer keeps its versioned runtime under
`$XDG_DATA_HOME/wallpaper-lab/releases/`. For a fresh build, the engine downloads
its SHA-256-pinned CEF 156 Linux x86_64 distribution. System GPU
libraries remain supplied by Arch and your driver. See [release tooling](docs/RELEASING.md)
for building the same release installer, and the release's complete source archive
for the app plus pinned submodules.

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
