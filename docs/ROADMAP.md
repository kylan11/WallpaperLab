# Wallpaper Studio roadmap

This record combines the application review in 0.32.0-beta.1 with the interface
work in 0.33.0-beta.1 and the startup, switcher and performance changes through
0.34.0-beta.5.
**Implemented** describes code in the published beta.
**Partial** identifies the missing test or product capability. **Open** items
need further work before a stable release. Each row points to a way to verify
the result. The [test report](../tests/RESULTS.md) separates historical and
current evidence.

## Performance work in 0.34.0-beta.5

These changes shipped in [beta.5](https://github.com/scolapvsta/WallpaperStudio/releases/tag/v0.34.0-beta.5). See [measurements and remaining checks](../tests/RESULTS.md#performance-checks).

| Priority | Change | Follow-up |
| --- | --- | --- |
| P0 | Wait for input or the idle deadline after Wayland buffer events. Restore particle includes guarded by the depth sampler. | Repeat on physical outputs and check depth-enabled materials against reference scenes. |
| P1 | Render eligible local PNG and JPEG files directly, including during transitions. Deliver repeat and release events through the installed launcher when the host already owns the session. | Measure a wider range of imports, keyboard layouts and cold launches. |
| P2 | Skip unchanged video presentations, bound River drawing to visible slots, index favorites and throttle inspector reads. | Profile decoder wakeups, shared-source mirror playback and thumbnail queue pressure separately. |

## Application readiness

| Priority | Area | Status and verification |
| --- | --- | --- |
| P0 | Renderer handoff | Implemented. Confirm process identity and readiness before retiring a working wallpaper. Test corrupt media, stop and restore with the [renderer fixtures](RENDERER_AND_IDLE_CHECKS.md). |
| P0 | Permissions and privacy | Implemented. Web network and media metadata access require separate choices. Check the local Web project policy, private D-Bus tests and [security guidance](../SECURITY.md). |
| P0 | Installation and user data | Implemented. Verify manifests, private files, staged runtime and rollback. Preserve user preferences on upgrade and removal. See [installer checks](PACKAGING_TEST_RESULTS.md). |
| P0 | Native login | Partial. Optional deployment and recovery checks exist. Resolve the reported compositor teardown crash and repeat real authentication, keyring, fallback and cold-boot checks before recommending it for routine use. |
| P1 | Performance | Implemented. Bound thumbnail work, reuse query results, throttle idle input and keep media queries off the rendering path. Compare the selector and renderer separately using [recorded workloads](RENDERER_AND_IDLE_CHECKS.md). |
| P1 | Library and input | Implemented. Keep Classic and the three selectable views. Verify Unicode search, rapid clicks, small windows, both Super keys and the in-app Super modifier with [private input tests](../tests/library_input.py). |
| P1 | Workshop and desktop integrations | Partial. Local imports, Caelestia, media, authenticated Steam search and real awww playback on virtual outputs have coverage. Verify a new Steam subscription and download and physical mixed-DPI outputs. |
| P1 | Multiple displays | Partial. Private output reconnect and restore checks exist. Repeat on physical displays through disconnect, sleep and resume across drivers. |
| P1 | Languages and appearance | Implemented. Audit the source catalog and diagnostic routes, check glyphs and rotate all palettes, languages and available font choices in [gallery tests](../tests/gallery_graphics.py). Native-speaker review and full assistive technology coverage remain open. |
| P2 | Contributor readiness | Implemented. Keep public build instructions, pinned patch queues, CI, security reporting, issue forms, licensing and release exports aligned. Follow [Contributing](../CONTRIBUTING.md) and [Releasing](RELEASING.md). |

## UI — interaction and feedback

The four library views are independent of the four carousel layouts. Choose a
view in **Settings → Appearance → Library view**. Keep the saved view, palette,
font and motion preference independent. The times below are design targets.
Actual frame timing depends on hardware and compositor scheduling.

| Interaction | Implemented behavior | Acceptance check |
| --- | --- | --- |
| 1. Buttons | Hover settles over 105 ms. A press compresses the face and releases over 120 ms. | A short click gives feedback. Dragging out cancels activation. The hit rectangle stays fixed. |
| 2. Switches | A 150 ms track animation follows the saved value. General Fonts uses the shared switch. | Toggle again during movement and verify the resulting preference. Tab and Space work without a mouse. |
| 3. Contextual messages | A short confirmation appears in the status row or settings footer. Longer errors and reversible actions have a close button. | A success message follows a completed action. The message leaves cards and settings actions accessible. |
| 4. Navigation | The selection marker follows the active tab or section. A 140 ms fade introduces the new content. | Change destinations in succession. The latest page accepts input immediately. |
| 5. Covers | A 160 ms hover samples up to 3.5% closer. Quick actions appear on hover or focus. Favorites keep their star. | Hover and reverse repeatedly. Check card geometry, artwork pixels, selection and right-click details. |
| 6. Loading | Static placeholders reserve thumbnail space while previews load. Workshop shows placeholder rows during an empty search request. | Check missing previews, delayed results, errors and empty filters. No indefinite shimmer runs at idle. |
| 7. Hints | Delayed hints explain compact controls on hover and keyboard focus. They are drawn within the window after clipping. | Check the first and last controls, click dismissal and switching between neighboring icons. |
| 8. Interruption and reduced motion | Transitions retarget from their current value. The fixed-size cache drops stale controls. Reduced motion skips interpolated moves and zoom. | Run the [motion test](../tests/ui_motion_test.c) and toggle Reduce motion while the selector is running. |
| 9. Language | Labels distinguish current, pending, completed and recoverable actions. Empty searches suggest a next step. | Check [catalog coverage](../tests/i18n_coverage.py), glyph fallback, long labels and the trash warning. |
| 10. Undo | The button or Ctrl+Z reverses the latest eligible favorite, order or view edit. Concurrent changes are checked under the controller lock. | Restore the previous order, preserve unrelated preferences and refuse to overwrite a newer edit. Use system trash to recover deleted files. |

### Switcher follow-up — 0.34.0-beta.1 and 0.34.0-beta.2

| Area | Implementation and acceptance |
| --- | --- |
| Wave | One pass over visible slots. Verify spacing, zoom, rapid steps, wrap, reverse, stationary reduced motion and clipped input with [Wave motion](../tests/wave_motion.py). |
| Selection | Thin UI accent on the independently chosen tray. Check all 760 palette pairs in the preferences test and sample [rendered pixels](../tests/switcher_colors_integration.py). |
| Window startup | The library, preview and shortcut now report an unavailable display or graphics context and exit cleanly. [Check both failures](../tests/display_unavailable.py) with an isolated profile. |
| Physical confirmation | Super+Tab was confirmed on Hyprland with 0.33. Repeat Wave transitions on the intended displays at their native refresh rates. |

### Desktop beta checks — 0.34.0-beta.3

| Area | Evidence and remaining work |
| --- | --- |
| Shortcut capture | Implemented. [Input regression](../tests/library_input.py) checks that the Super target stays put and Esc leaves Settings open before the next recording. |
| Carousel timing | Implemented. [Wave](../tests/wave_motion.py) checks 144 and 240 Hz targets, lower settled cadence, missing refresh information and reduced motion. Verify presentation on physical displays. |
| Login | Partial. [Supervisor tests](../tests/login_deploy_test.py) cover stalled exit, fallback, long credential entry and private process cleanup. Recheck a newly published bundle on hardware. |
| Display recovery | Partial. Virtual output power, reconnect, mixed scales, independent video playback and fullscreen pause passed. Repeat with a real sleep cycle and physical cables. |
| Release | Superseded by [0.34.0-beta.4](https://github.com/scolapvsta/WallpaperStudio/releases/tag/v0.34.0-beta.4). [Verification](../tests/RESULTS.md#public-release-verification) covers the tag, CI, rollback and public downloads. Follow the [release procedure](RELEASING.md) for future builds. |

### Compact Wave — 0.34.0-beta.4

Restore the original 80% pitch with a smooth handoff between foreground
covers. Remove card shadows and the Wave tray. Check the single-cover alpha
channel, selected cover, wrapping and motion with [Wave tests](../tests/wave_motion.py).

## Before stable 1.0

- **Open** — reproduce and resolve the compositor teardown issue. Record the
  login and recovery matrix on supported hardware.
- **Open** — repeat clean installation, upgrade and rollback on additional Arch
  systems. Verify the supported GPU, multi-monitor and suspend combinations.
- **Open** — validate the remaining live integrations, review translations with
  native speakers and assess keyboard and screen-reader access with users.
- **Open** — publish the compatibility matrix, remaining limitations and recovery
  instructions alongside the release candidate. A maintainer decides on stable
  status separately. See [current limitations](STATUS.md#known-issues-and-limits).
