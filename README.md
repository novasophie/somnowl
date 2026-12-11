# 🦉 Somnowl

**A desktop owl that runs a real model of your sleep pressure, and knows when caffeine is lying to you.**

Somnowl sits in the corner of your screen. Every drink you log and every
night you sleep feeds a computational neuroscience model:

* **Borbély's two-process model**: adenosine-linked sleep pressure
  (Process S) builds while you're awake and drains while you sleep, gated by
  your circadian rhythm (Process C).
* **Caffeine pharmacokinetics**: absorption and a ~5 h half-life.
* **Adenosine receptor blockade**: caffeine *hides* sleep pressure instead
  of removing it. The owl glows amber with the pressure that's waiting for you.

Its eyelids droop with your real (modelled) drowsiness. At 3 AM it puts up a
full-screen "go to bed" card that you can snooze, but only after 10 seconds.

Built for **NeuroQuest 2026: Exploring the Science of the Mind**.
Full equations, parameters, calibration and limitations: [`docs/SCIENCE.md`](docs/SCIENCE.md).

![Club-Mate at 17:00](docs/figures/2_club_mate_hidden_pressure.png)

## Run it (Windows)

```powershell
cd D:\Coding\somnowl
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest                 # model tests, including the Drake 2013 calibration
python -m somnowl      # the owl appears bottom-right
```

* **Drag** to move · **click** to show/hide the speech bubble · **hover** for numbers
* **Right-click** → log a drink, going to sleep / I'm awake, show my curves, settings

Your log lives in `%LOCALAPPDATA%\Somnowl\log.json`.

## Reproduce the results

```powershell
python fit_emax.py      # fits caffeine efficacy to Drake et al. 2013
python experiments.py   # regenerates docs/figures/*.png
```

## Layout

```
somnowl/model/sleep.py      two-process model (Process S, C, thresholds, calibration)
somnowl/model/caffeine.py   PK (one-compartment) + receptor occupancy
somnowl/model/simulate.py   combines both; free-running or log-driven
somnowl/engine.py           log → what the owl shows and says
somnowl/pet/                PySide6 owl, menu, curves window, 3 AM nudge
experiments.py, fit_emax.py figures + calibration for the write-up
```

*Not a medical device. Educational model with average-adult parameters.*
