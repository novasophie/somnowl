# Somnowl

**A desktop owl that runs a real model of your sleep pressure, and knows when caffeine is lying to you.**

Built for **NeuroQuest 2026: Exploring the Science of the Mind.**

[![Tests](https://github.com/novasophie/somnowl/actions/workflows/tests.yml/badge.svg)](https://github.com/novasophie/somnowl/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/novasophie/somnowl)](https://github.com/novasophie/somnowl/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**[▶ Watch the 2-minute demo](https://github.com/novasophie/somnowl/releases/latest/download/somnowl_demo.mp4)** ·
**[The science in full](docs/SCIENCE.md)** ·
**[One-page poster](docs/figures/submission/poster.png)** ·
**[NeuroQuest write-up](docs/SUBMISSION.md)**

![The owl's six moods](docs/figures/demo/owl_moods.gif)

Somnowl is a small pixel-art owl that sits in the corner of your screen. You tell it when you
drink something with caffeine and when you go to sleep or wake up. It feeds that log into a
computational model of sleep regulation and shows you, minute by minute, how much sleep
pressure your brain is carrying. It also shows how much of that pressure caffeine is
currently hiding from you.

| The owl | Your curves | The late-night nudge |
|---|---|---|
| ![pet](docs/figures/demo/pet.png) | ![curves](docs/figures/demo/curves.png) | ![nudge](docs/figures/demo/nudge.png) |

---

## Download

**[⬇ Get the latest release](https://github.com/novasophie/somnowl/releases/latest)** — Windows, macOS and Linux, no Python needed

| File | Platform | What it is |
|---|---|---|
| `SomnowlSetup-<version>.exe` | Windows | **Installer (recommended).** Installs just for you, no admin rights. Adds a Start-menu shortcut, and optionally a desktop shortcut and "Start Somnowl when I sign in". |
| `Somnowl.exe` | Windows | **Portable.** One file, nothing installed: put it anywhere and double-click it. |
| `Somnowl-macOS.zip` | macOS | Portable. Unzip and open. Unsigned, so the first time use **right-click → Open**. |
| `Somnowl-Linux` | Linux | Portable. `chmod +x Somnowl-Linux && ./Somnowl-Linux`. |

The macOS and Linux builds are the same owl and the same model. Only "Start with
Windows" and the system tray are Windows-only; everything else works.

**Windows SmartScreen warning.** Somnowl isn't code-signed (that costs money a student
project doesn't have), so the first time you run it Windows may say *"Windows protected
your PC"*. Click **More info → Run anyway**. You can check the source and build it
yourself if you prefer (see [Install](#install)).

**Uninstall.** Installer version: *Settings → Apps → Installed apps → Somnowl → Uninstall*.
Portable version: delete `Somnowl.exe` (and untick "Start with Windows" first if you turned
it on). Either way, your log stays in `%LOCALAPPDATA%\Somnowl` until you delete that folder.

**Prefer to build it yourself?** Every tagged release is built from this source by GitHub
Actions (*Actions → Release*), and you can run that workflow yourself or follow
[Build the .exe](#build-the-exe).

**Try it as a brand-new user.** Somnowl only shows its first-time setup and the basics tour
when it finds no log. To see them again without losing anything, quit Somnowl and rename
`%LOCALAPPDATA%\Somnowl` (for example to `Somnowl-backup`), then start it. To go back to your
real log, quit, delete the new `Somnowl` folder and rename the backup back.

By installing or using Somnowl you agree to the **[Terms of Use](TERMS.md)**. In short: it's
an educational model, not medical advice; it comes with no warranty; and everything you log
stays on your PC.

---

## The neuroscience in one minute

While you are awake, **adenosine** builds up in the brain. It binds to A1 and A2A
adenosine receptors and makes you feel sleepy. Sleep clears it again. On top of that, a
roughly 24-hour **circadian rhythm** decides when the brain is willing to fall asleep or
wake up.

Somnowl models this with three pieces:

1. **Borbély's two-process model (1982).** Process S, the homeostatic sleep pressure,
   rises while you are awake and falls while you sleep. Two circadian thresholds
   (Process C) form a "sleep gate" and a "wake gate". You fall asleep when S reaches the
   upper gate and wake up when it drops to the lower one.
2. **Caffeine pharmacokinetics.** A one-compartment model with first-order absorption and
   elimination. The half-life is about 5 h by default and is adjustable, because it ranges
   from roughly 1.5 to 9.5 h between people.
3. **Adenosine receptor blockade.** Caffeine is a competitive antagonist at adenosine
   receptors. The model converts the caffeine concentration into receptor occupancy
   (K_i ≈ 20 µM, from the human range in Fredholm et al. 2011) and lowers *felt*
   pressure by that amount. **True pressure is left alone.** The gap between the two is
   the "hidden" pressure. The owl shows it as an amber glow, and it comes back once the
   caffeine wears off.

The one free parameter, caffeine's maximum effect (E_max = 0.32), is **fitted to a
real experiment**. Drake et al. (2013) gave 400 mg of caffeine 0, 3 or 6 hours before
bedtime and measured sleep with a sleep diary and a validated EEG headband (the study
did not use polysomnography). Even 6 hours before bed, objectively measured sleep fell
by more than an hour.

**Where the model is wrong, and we show it.** Somnowl predicts that a dose closer to
bedtime costs more sleep (90 / 74 / 59 min for 0 / 3 / 6 h). Drake measured no such
gradient — all three timings cost 1.1-1.2 h, and the paper says the three times "did
not produce differential sleep disruption". Our model couples the effect to the caffeine
concentration at bedtime; reality is far less time-dependent, plausibly because
caffeine's active metabolite paraxanthine, which we do not model, carries the effect
further. [`docs/SCIENCE.md`](docs/SCIENCE.md) sets this out in full.

Every parameter is a population average, so we also swept each across its published
inter-individual range and re-fitted the model from scratch at every setting. The
everyday prediction barely moves (23-24 min as the sleep time constant varies by a
factor of two), but the sweep found two real limits: E_max and K_i are not separately
identifiable, and at the fast end of the caffeine half-life range the calibration
cannot be met at all, so Somnowl overstates a late coffee for fast metabolisers.

![sensitivity analysis](docs/figures/5_sensitivity.png)

### The app shows a range, not a number

Because of that sweep, Somnowl does not put a single minute on screen. Every time it
names a moment it shows the range across a 33-member parameter ensemble spanning the
published spread of caffeine half-life, receptor affinity and the build-up rate of
sleep pressure, with **E_max re-fitted to Drake 2013 at every member** so the range
does not count the same uncertainty twice. Settings where no E_max reproduces Drake
are thrown out rather than shown as predictions.

With no caffeine on board the range collapses to about a minute. Add a late 100 mg
and the sleep gate spreads over half an hour — the app gets visibly less sure exactly
when caffeine is what makes it unsure.

It is a lower bound on the uncertainty, not a confidence interval: against Drapeau
2006, a study the model was never fitted to, the entire range still misses the
measured answer. The app says so where it draws the range.

Full equations, every parameter with its source, the validation, the sensitivity
analysis, how the ensemble is built and an honest list of limitations are in
**[`docs/SCIENCE.md`](docs/SCIENCE.md)**.

---

## Install

### Option A: the standalone app (Windows, no Python needed)

Download the installer or `Somnowl.exe` from the [Releases page](https://github.com/novasophie/somnowl/releases/latest)
(see [Download](#download)), or build it yourself (see [Build the .exe](#build-the-exe)).
The owl appears in the middle of the screen, and a 3-step welcome asks for your usual
bedtime and wake time.

### Option B: from source (Windows, macOS, Linux)

You need **Python 3.13**.

```bash
git clone https://github.com/novasophie/somnowl.git
cd somnowl
python -m venv .venv
# Windows:   .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
python -m somnowl
```

Run the tests, including the Drake 2013 calibration check:

```bash
pytest
```

"Start with Windows" and the system tray work on Windows. On other systems the owl itself
runs, and that option does nothing. Every release is built and tested on all three
platforms by GitHub Actions.

---

## How to use it

| You want to… | Do this |
|---|---|
| Learn the basics | A short tour runs after first-time setup. Replay it any time: right-click → **Basics tour…** |
| Log a coffee | Right-click the owl → **I drank…** → pick a drink, or use a one-click **Quick log** chip |
| Log your own drink | **I drank… → Custom amount…**, or save it with **Edit my drinks…** |
| Fix a mistake | Click **Undo** on the toast, press **Ctrl+Z**, or use **Delete a recent drink** |
| Go to bed / get up | Right-click → **Going to sleep** / **I'm awake** |
| See the science | Right-click → **Show my curves** |
| See your week | Right-click → **Weekly summary…** |
| Make the owl bigger | Right-click → **Owl size**, or **Ctrl + mouse wheel** over the owl |
| Move it | Drag it. Click it to show or hide the speech bubble. Hover for the exact numbers |
| Keep it in one place | Drag it where you want, then right-click → **Lock position here**. It opens there every time and can't be dragged by accident. Unlocked, it opens in the middle of the screen |
| Personalise the model | **Settings…**: body mass, caffeine half-life, usual sleep times (or **Use my logged schedule**), bedtime nudge, owl size, start with Windows |
| Try the experimental science | **Settings → Science (experimental)**: caffeine tolerance and a skewed circadian rhythm |
| Get your data out | Right-click → **Export log as CSV…** |

**What the owl's mood means**

| Mood | When |
|---|---|
| 😊 happy | Low sleep pressure: you're well rested |
| 😐 idle | Normal daytime pressure |
| ⚡ wired | Caffeine is hiding a noticeable amount of pressure |
| 😪 sleepy | Close to your sleep gate, or still groggy in the first ~20 minutes after waking (sleep inertia) |
| 😠 grumpy | You are past your sleep gate and still up |
| 💤 asleep | You logged that you are sleeping |

**The bedtime nudge.** From your nudge time (03:00 by default, any time 18:00–05:59)
until 06:00, a full-screen card asks you to go to bed. "15 more minutes" unlocks after
10 seconds, so it is annoying but never a trap. You can pause it for tonight from the tray
menu.

Your data stays on your computer, in `%LOCALAPPDATA%\Somnowl\log.json` on Windows or
`~/.local/share/somnowl/log.json` elsewhere. Nothing is sent anywhere.

---

## Examples

All numbers below come straight from the model (`somnowl.engine.read`). Pressure is in
model units, where 0 is fully rested and the sleep gate sits around 0.6–0.75.

### Example 1: a Club-Mate at 17:00

You slept 23:00–07:00 and drink a 500 ml Club-Mate (100 mg) at 17:00.

| Time | True pressure S | What you feel | Hidden by caffeine | Receptors blocked |
|---|---|---|---|---|
| 16:00 | 0.45 | 0.45 | 0.00 | 0 % |
| 18:00 | 0.50 | 0.44 | 0.06 | 39 % |
| 21:00 | 0.58 | 0.52 | 0.06 | 30 % |
| 23:00 | 0.62 | 0.58 | 0.05 | 24 % |

At 18:00 you feel *less* tired than at 16:00, even though your real pressure went up.
The sleep gate moves from 23:00 to about **23:54**, and the model predicts roughly
**23 minutes less sleep** if you can sleep in. Those are the single best guesses, which
is why the app itself shows this as **23:40–00:10** instead (see below).

![Club-Mate at 17:00](docs/figures/2_club_mate_hidden_pressure.png)

You can reproduce the table yourself:

```python
from datetime import datetime
from somnowl.store import Log
from somnowl.engine import read

log = Log()
log.go_to_sleep(datetime(2026, 12, 11, 23)); log.wake_up(datetime(2026, 12, 12, 7))
log.add_drink(100, "Club-Mate (500 ml)", datetime(2026, 12, 12, 17))
r = read(log, datetime(2026, 12, 12, 18))
print(f"S={r.state.s:.2f} felt={r.state.s_felt:.2f} hidden={r.state.hidden:.2f}")
print(r.message)   # what the owl says
```

### Example 2: the same coffee, closer to bed (Drake et al. 2013)

400 mg of caffeine taken 0, 3 or 6 hours before a 23:00 bedtime:

| Taken | Predicted sleep lost |
|---|---|
| at bedtime | 90 min |
| 3 h before | 74 min |
| 6 h before | 59 min |

Even a coffee 6 hours before bed still costs about an hour, which matches Drake's
finding that 400 mg at 6 h cut objectively measured sleep by more than an hour
(70.8 min). The *shape* across the three timings does not match: Drake measured
64.8 / 68.4 / 70.8 min, no gradient at all. The figure shows both.

![Drake 2013 comparison](docs/figures/3_drake_2013_comparison.png)

### Example 3: the 3 AM owl

An energy drink at 22:00, bed at 03:00, alarm at 07:00. The next day starts with much
higher pressure than after a normal night, and it takes another full night to recover.
This is the night the owl's 3 AM nudge exists for.

![3 AM school night](docs/figures/4_3am_school_night.png)

### Example 4: what if you're a heavy coffee drinker?

In **Settings → Science (experimental)**, set *Habitual caffeine use* to 0.5. The same
6-hours-before dose now costs about **29 min** instead of 59. Tolerance blunts caffeine's
effect on felt pressure, but the true pressure underneath is the same. See
`docs/SCIENCE.md` §5 for why this is a "what if" rather than a fitted value.

---

## Reproduce the results

```bash
python fit_emax.py                 # fits E_max to Drake et al. 2013
python tools/fit_ensemble.py       # re-fits the 33-member ensemble behind every range shown
python experiments.py              # regenerates docs/figures/1-6
python tools/make_demo_media.py    # mood GIF + window screenshots in docs/figures/demo/
python tools/make_owl_sprites.py   # regenerates every owl frame from tools/owl_idle_src.png
pytest                             # 126 tests: model, calibration, ensemble, storage, every window
```

## Build the .exe

```powershell
pip install -r requirements-dev.txt
pyinstaller --noconfirm --windowed --onefile --name Somnowl --icon installer/somnowl.ico --paths . --add-data "somnowl/pet/sprites:somnowl/pet/sprites" --add-data "somnowl/pet/fonts:somnowl/pet/fonts" somnowl/__main__.py
```

The result is `dist\Somnowl.exe`, about 78 MB with sprites, font and the chart library included.

### Build the installer

Install [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`),
build the .exe as above, then:

```powershell
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DAppVersion=1.0.0 installer\somnowl.iss
```

This makes `dist\SomnowlSetup-1.0.0.exe`. The script is [`installer/somnowl.iss`](installer/somnowl.iss):
a per-user install into `%LOCALAPPDATA%\Programs\Somnowl`, the [Terms of Use](TERMS.md) as
the page you must accept, and an uninstaller that closes the owl and removes its
"Start with Windows" entry but keeps your log. (If winget put Inno Setup under
`%LOCALAPPDATA%\Programs\Inno Setup 6`, use that path.)

### Publish a release

Push a version tag:

```bash
git tag v1.0.0 && git push origin v1.0.0
```

[`.github/workflows/release.yml`](.github/workflows/release.yml) then runs the tests on
Windows, builds `Somnowl.exe` and `SomnowlSetup-1.0.0.exe`, and attaches both to a GitHub
Release for that tag. Running the workflow by hand (*Actions → Release → Run workflow*)
builds the same two files as a downloadable artifact without making a release.

## Project layout

```
somnowl/model/sleep.py      two-process model: Process S, C, thresholds, calibration, sleep inertia
somnowl/model/caffeine.py   caffeine PK (one compartment) + adenosine-receptor occupancy
somnowl/model/simulate.py   combines both; free-running or driven by your log
somnowl/engine.py           log -> what the owl shows and says
somnowl/store.py            the log: settings, drinks, sleeps, undo, CSV export, crash-safe saving
somnowl/summary.py          weekly summary (no UI, testable)
somnowl/pet/                PySide6 owl, menus, curves, settings, onboarding, nudge, toast
somnowl/pet/sprites/        pixel-art owl frames
experiments.py, fit_emax.py figures and calibration for the write-up
docs/SCIENCE.md             the model in full, with references
docs/ROADMAP.md             what's done and what's next
docs/design/                the design system
installer/                  Inno Setup script + app icon
.github/workflows/          release build (tag v* -> GitHub Release)
tests/                      pytest suite
```

## Limitations

This is an educational model with average-adult parameters, **not a medical device**.
It does not measure anything about your brain. It only knows what you log. Process S is
an abstract quantity linked to adenosine, not a concentration. Individual differences
in caffeine metabolism, light exposure and chronotype are only partly captured. The full
list is in [`docs/SCIENCE.md` §6](docs/SCIENCE.md).

## References

The full list, with links, is in [`docs/SCIENCE.md`](docs/SCIENCE.md#references). The key sources:

* Borbély AA (1982). A two process model of sleep regulation. *Human Neurobiology* 1:195–204.
* Daan S, Beersma DGM, Borbély AA (1984). Timing of human sleep: recovery process gated by a circadian pacemaker. *Am J Physiol* 246:R161–R178.
* Drake C, Roehrs T, Shambroom J, Roth T (2013). Caffeine effects on sleep taken 0, 3, or 6 hours before going to bed. *J Clin Sleep Med* 9(11):1195–1200.
* Fredholm BB et al. (2011). Nomenclature and classification of adenosine receptors: an update. *Pharmacol Rev* 63(1):1–34.
* Seng KY et al. (2009). Population pharmacokinetics of caffeine in healthy male adults. *J Clin Pharm Ther* 34(1):103–114.
* Lelo A et al. (1986). Comparative pharmacokinetics of caffeine and its primary demethylated metabolites. *Br J Clin Pharmacol* 22(2):177–182.
* Rusterholz T, Dürr R, Achermann P (2010). Inter-individual differences in the dynamics of sleep homeostasis. *Sleep* 33(4):491–498.
* Jewett ME et al. (1999). Time course of sleep inertia dissipation in human performance and alertness. *J Sleep Res* 8(1):1–8.
* EFSA NDA Panel (2015). Scientific opinion on the safety of caffeine. *EFSA Journal* 13(5):4102 (caffeine content of drinks).

## Licence

Somnowl's own code and artwork are released under the **[MIT licence](LICENSE)**. The
`somnowl/model/` package has no Qt dependency, so you can reuse the two-process model and
the caffeine pharmacokinetics on their own for teaching or research.

Installing the Windows build also means accepting the [Terms of Use](TERMS.md), which
cover the "not a medical device" point and where your data lives.

## AI tool disclosure

This project was built with AI assistance (Anthropic's Claude), as the NeuroQuest rules
require us to disclose. What the AI did, what we did, and how scientific integrity was
kept are set out in full in
[`docs/SUBMISSION.md`](docs/SUBMISSION.md#ai-tool-disclosure). No data were generated by
AI and presented as results: every figure is computed by the code in this repository and
reproducible with `python experiments.py`.

## Credits

* **Font:** [Pixelify Sans](https://fonts.google.com/specimen/Pixelify+Sans) © The Pixelify Sans Project Authors, SIL Open Font License 1.1 (`somnowl/pet/fonts/OFL.txt`).
* **Owl:** the base pixel-art sprite comes with the project. The mood, blink, look and stretch frames are generated from it by `tools/make_owl_sprites.py`.
* **Libraries:** PySide6 (Qt for Python), Matplotlib (with NumPy and Pillow), PyInstaller, pytest.
* Drink caffeine values: EFSA 2015 and product labels (Club-Mate: 20 mg/100 ml).
* **Installer:** [Inno Setup](https://jrsoftware.org/isinfo.php). Third-party licences are listed in [TERMS.md](TERMS.md#9-third-party-components).
