# Somnowl: feature scope & roadmap

*Status as of 2026-12-12.*

## Scope: what Somnowl is (and isn't)

**Is:** a desktop pet owl that runs a real two-process sleep model plus caffeine
pharmacology on your own drink and sleep log, and shows the result as a mood, a
meter and plain-language advice. It is a science-communication project for
NeuroQuest 2026.

**Isn't:** a medical device, a sleep tracker with sensors, a mobile app, or a
social or cloud product. Everything stays local in one JSON file.

Core loop: **log a drink or sleep → the model updates → the owl's mood, meter and
bubble change → late at night the owl nudges you to bed.**

---

## ✅ What we already have

### Model (`somnowl/model/`)
- [x] Borbély two-process model: Process S builds and decays, Process C is a sinusoid, with upper and lower gates
- [x] Gates calibrated from the user's usual bedtime and wake time
- [x] One-compartment caffeine pharmacokinetics (absorption, half-life, body mass)
- [x] Adenosine-receptor occupancy that *hides* pressure (felt S vs. true S)
- [x] E_max fitted to Drake et al. 2013 (`fit_emax.py`)
- [x] Look-ahead: when the sleep gate opens, and when caffeine clears below 10% occupancy
- [x] Tests, including the Drake calibration (`tests/`)

### Engine & data
- [x] `engine.read()` turns the log into state, predictions and a message, with no Qt so it can be tested
- [x] JSON log with atomic save in `%LOCALAPPDATA%\Somnowl\log.json`
- [x] Assumes your usual schedule before the first logged night, so a fresh install isn't "awake for days"
- [x] Drink presets (EFSA values) plus a custom mg amount

### Desktop pet (`somnowl/pet/`)
- [x] Frameless, always-on-top, translucent, draggable owl
- [x] **Pixel-art owl sprite** (new) drawn at 2× with crisp pixels
- [x] **7 mood frame sets** (new), each with 2 breathing frames: `idle`, `happy`, `sleepy`, `grumpy`, `wired`, `asleep`, `blink`
- [x] **Animation** (new): breathing loop (slower when asleep), random blinks, floating fading "z"s
- [x] Mood follows the model (`mood_for`): asleep → past gate = grumpy → caffeinated = wired → drowsy = sleepy → rested = happy → idle
- [x] Amber halo sized by the hidden pressure
- [x] Speech bubble (click to toggle), S/felt/hidden meter with L and H gates, hover tooltip
- [x] Right-click menu: log drink, sleep/wake, curves window, settings, quit
- [x] "Show my curves": last 36 h plus 12 h predicted (matplotlib)
- [x] 3 AM full-screen nudge with a 10 s snooze lock

### Assets & docs
- [x] `tools/make_owl_sprites.py` regenerates every mood frame from `owl_idle_src.png` (see `docs/figures/owl_moods.png`)
- [x] `docs/SCIENCE.md` (equations, parameters, calibration, honest limitations) and 4 figures from `experiments.py`

---

## ❌ What's still missing

### Must-have before submission (P0)
- [x] **Citation TODO** in SCIENCE.md: K_i = 20 µM checked against Fredholm et al. 2011 (IUPHAR, Pharmacol Rev 63:1, Table 4: human caffeine K_i ≈10–45 µM); the 1999 review couldn't be accessed. Volume sourced: Lelo 1986, IOM 2001
- [x] **Settings can't change usual bedtime/wake**, though calibration depends on them. Add these fields
- [x] **Undo / delete a logged drink or sleep.** A misclick right now stays in the log forever
- [x] **Packaging:** no `[build-system]`, and sprites aren't declared as package data. Ship a PyInstaller `.exe` or a wheel
- [x] Demo script and screenshots/GIF of each mood for the write-up (`tools/make_demo_media.py`)

### Owl & animation (P1)
- [x] Reactions to events: a hop when a drink is logged, a stretch on "I'm awake" (any asleep → awake reading), a startle (wired eyes + 2 px jump) when the nudge fires; reduced motion drops the jumps
- [x] High DPI (spec §1.4): `owl.sprite_side()` draws each art pixel as `floor(scale × devicePixelRatio)` physical px (min 1), centred, branch row kept, corner snapped to the physical grid
- [x] Mood transitions (blink before a mood change, sleepy → blink → asleep), halo fade, reduced-motion support
- [x] Owl size: Small / Medium / Large (1×/2×/3×) from Settings, right-click menu or Ctrl+wheel
- [x] Design system applied: variation A everywhere, B for the curves chart (`somnowl/pet/theme.py`)
- [x] Undo toast, pixel menu icons, pixel tray owl with caffeine/asleep states, quick-log chips
- [x] First-run onboarding, broken-log recovery (renamed, never deleted), empty-state message (yields to "go to bed" once drowsiness ≥ 0.75)
- [x] Idle variety every 20–40 s while idle/happy: look left/right (iris shifted 2 px, toward the mouse when it's off to one side), wing ruffle (generated frames)
- [ ] Hand-drawn frames for poses the eye-repaint generator can't make (wings, head tilt)
- [x] Bubble/zzz text readable on light desktop backgrounds (zzz outlined, bubble dark); non-Windows font fallback in `theme.UI_FAMILIES` / QSS; "fi" ligature fixed in QSS widgets via the app font
- [x] Menu shortcut hint "Ctrl+Z" reads as "Ctrl+2" in Pixelify (font has no alternate Z): drop `"\tCtrl+Z"` from the undo label in `app.py` (the QShortcut stays)
- [ ] Optional: hide the branch / perch the owl on the taskbar edge

### Product (P1)
- [x] Single proper Settings dialog instead of a chain of input boxes
- [x] System tray icon (show/hide owl, quick-log)
- [x] Start with Windows (opt-in)
- [x] Multi-monitor: remember the last position instead of always using the primary screen's corner
- [x] Editable drink list: I drank… → Edit my drinks… (add, rename, delete; shown in menus, tray and quick-log chips)
- [x] Single-instance guard (launching twice gives two owls)

### Model (P2, from SCIENCE.md limitations)
- [x] Naps (S decays during short sleeps; naps excluded from schedule suggestions) and sleep inertia (`State.inertia`, model only, not yet shown in the UI)
- [x] Caffeine tolerance in habitual users (`settings.caffeine_tolerance`, off by default; still needs a Settings control)
- [x] Skewed circadian curve (`settings.skewed_circadian`, off by default; still needs a Settings control)
- [ ] Light-driven phase shifts
- [x] Personal calibration: `Log.suggest_schedule()` gives median bedtime/wake from ≥3 nights (still needs UI). Half-life inference dropped as not identifiable from a self-reported log (SCIENCE.md §5)

### Nice-to-have (P3)
- [x] Weekly summary: sleep debt, caffeine after 14:00, average bedtime (`somnowl/summary.py`, right-click and tray)
- [x] Export log as CSV (format in README)
- [ ] Localisation

---

## Roadmap

| Phase | Goal | Contents |
|---|---|---|
| **1 · Submission-ready** (now → NeuroQuest deadline) | It works and is honest | P0 list: citation check, bedtime/wake settings, undo, `.exe` build, demo GIF |
| **2 · Alive owl** | It feels like a pet | Event reactions, mood transitions, idle variety, light-theme text fix, hand-drawn extra frames |
| **3 · Daily driver** | You keep it running | Settings dialog, tray icon, autostart, position memory, custom drinks, single instance |
| **4 · Smarter model** | Better science | Naps + inertia, tolerance, personal calibration, weekly summary |

Suggested next three tasks: **(1)** bedtime/wake in settings, **(2)** undo last entry,
**(3)** a PyInstaller build that bundles `somnowl/pet/sprites/`.
