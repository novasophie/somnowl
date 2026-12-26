# NeuroQuest 2026 submission — Somnowl

*Ready to paste into Devpost. Judging weights: Scientific Accuracy 30%, Innovation &
Creativity 25%, Potential Impact 20%, Execution & Quality 15%, Presentation 10%.*

---

## Filling in the Devpost form

Field by field. Everything below this section is the body text.

| Devpost field | What to put in |
|---|---|
| **Project name** | `Somnowl` |
| **Elevator pitch** (200 char max) | *A desktop owl that runs Borbely's two-process sleep model and caffeine pharmacokinetics on your own log, and shows you the sleep pressure caffeine is hiding instead of removing.* (177 characters) |
| **Project details** | Everything from "Scientific background" to the end of this file. Devpost takes Markdown, so it can be pasted as is. |
| **Built with** | `python` `pyside6` `qt` `matplotlib` `numpy` `pillow` `pyinstaller` `pytest` `inno-setup` `github-actions` `computational-neuroscience` |
| **Try it out links** | `https://github.com/novasophie/somnowl` and `https://github.com/novasophie/somnowl/releases/latest` |
| **Video demo link** | The public URL of `docs/figures/demo/somnowl_demo.mp4` after uploading it. **Required field in practice: judges watch this first.** |
| **Image gallery** | `docs/figures/submission/cover.png` first, then `poster.png`, then the figures from `docs/figures/` |
| **Team members** | Everyone who worked on it must be added before the deadline, or they get no award. |

**Before pressing submit, check:**

- [ ] The video is uploaded somewhere public and the link works in a private window
- [ ] The AI disclosure section below is present and still accurate for how you worked
- [ ] Team members are all listed
- [ ] The repository is public and the latest release has its files attached

## Project title

**Somnowl — the desktop owl that knows when caffeine is lying to you**

## Tagline

A pixel-art desktop pet that runs Borbély's two-process model of sleep regulation and
caffeine pharmacokinetics on your own log, and shows you the sleep pressure caffeine is
hiding rather than removing.

---

## Scientific background

Two mechanisms decide when you feel sleepy.

**Homeostatic pressure (Process S).** While you are awake, adenosine accumulates in the
brain. Acting mainly at A1 and A2A receptors, it suppresses arousal-promoting circuits,
and sleep clears it again. In Borbély's two-process model (Borbély 1982; Daan, Beersma &
Borbély 1984), this is abstracted as a quantity S that rises exponentially while awake
and decays exponentially while asleep. Its physiological correlate is EEG slow-wave
activity in NREM sleep.

**Circadian timing (Process C).** A roughly 24-hour rhythm from the suprachiasmatic
nucleus modulates two thresholds: an upper gate H, at which sleep begins, and a lower
gate L, at which waking occurs. Sleep timing emerges from where S meets these gates.

**Where caffeine enters.** Caffeine is a competitive antagonist at adenosine receptors.
This is the pharmacological fact the whole project is built around, and it has a
consequence most people never see: caffeine does not clear adenosine and does not reduce
sleep pressure. It blocks the receptors that report it. The pressure keeps building
underneath, invisible, and returns as the caffeine is eliminated.

## Motivation

Ask a student at 1 a.m. why they are still awake and the answer is usually "I'm not
tired yet." That sentence is a measurement error. They are reporting receptor occupancy,
not physiological state.

Sleep-tracking apps do not fix this. They record what already happened — you slept badly,
here is a score — and they treat caffeine as a logged habit rather than as a
pharmacological intervention with a predictable, quantifiable effect on tonight.

We wanted the invisible variable made visible, in real time, in a form you cannot ignore:
not a chart you open deliberately, but a creature sitting on your desktop whose mood is
the model's output. The scientific question driving the build was concrete: **given only
a self-reported log of drinks and sleep, can a published, parameterised model tell a user
something true and non-obvious about their own nervous system right now?**

## What it does

A small pixel-art owl lives in the corner of the screen. You tell it when you drink
something with caffeine and when you sleep or wake. From that log it continuously
computes:

- **S** — true homeostatic sleep pressure
- **S_felt** — the pressure you can actually perceive, after receptor blockade
- **hidden = S − S_felt** — the gap, drawn as an amber glow around the owl
- **receptor occupancy** — the fraction of adenosine receptors currently blocked
- **your sleep gate** — the clock time at which the model says sleep becomes easy, and
  how far caffeine has pushed it back

Every one of those times is shown as a **range, not a number** — the spread across a
33-member parameter ensemble, with the single best guess demoted to a footnote. With no
caffeine on board the range collapses to about a minute; add a late 100 mg and the sleep
gate spreads over half an hour. The app is visibly less sure exactly when caffeine is
what makes it unsure.

The owl's mood *is* the model state: happy when rested, sleepy near the gate, grumpy past
it, wired when caffeine is masking a noticeable amount of pressure, asleep when you are.
A "Show my curves" window plots the last 36 h and 12 h ahead with a plain-language
summary. After a set hour a full-screen card asks you to go to bed, with a snooze that
unlocks only after 10 seconds — annoying on purpose, never a trap.

The point is the amber glow. It is the number nobody has ever shown you about yourself.

## Methodology

Three layers, each with sourced parameters. Full equations, every value with its
citation, and the validation are in [`docs/SCIENCE.md`](SCIENCE.md).

**1. Two-process model.** Exact exponential solutions, so results are independent of step
size (regression-tested):

```
awake:   S(t+Δt) = 1 − (1 − S(t))·e^(−Δt/τ_r)
asleep:  S(t+Δt) = S(t)·e^(−Δt/τ_d)
C(t) = sin(2π(t − φ)/24)
H(t) = H₀ + a·C(t)      L(t) = L₀ + a·C(t)
```

τ_r = 18.18 h, τ_d = 4.2 h, a = 0.12 (Daan et al. 1984); φ = 11 h places the circadian
minimum near 05:00, close to the core-body-temperature minimum. H₀ and L₀ are not
hand-tuned: they are **solved analytically** so that the user's own stated bedtime and
wake time form a stable cycle of the model.

**2. Caffeine pharmacokinetics.** One-compartment model with first-order absorption and
elimination, the form that best describes population data (Seng et al. 2009):

```
C(t) = F·D·k_a / (V·(k_a − k_e)) · (e^(−k_e·t) − e^(−k_a·t)),   k_e = ln2 / t½
```

t½ = 5 h by default and user-adjustable, because it genuinely ranges from about 1.5 to
9.5 h between people (IOM 2001); k_a = 4.94 h⁻¹ gives a peak at ≈45 min; V = 0.6 L/kg ×
body mass. Sanity check: 100 mg in a 60 kg person peaks at ≈2.5 mg/L ≈ 13 µM, ≈45 min after the drink.

**3. Receptor occupancy — the layer that makes the point.**

```
occupancy = c / (c + K_i),  K_i = 20 µM
S_felt = S · (1 − E_max · occupancy)
```

K_i = 20 µM is one effective affinity standing in for several subtypes; human caffeine
K_i values span roughly 10–45 µM (Fredholm et al. 2011, Table 4). **S itself is never
modified.** Only perception is. Sleep onset is driven by S_felt crossing H, which is why
caffeine delays the gate while the underlying debt keeps accruing.

**Calibration.** The model has exactly **one free parameter**, E_max, the maximum
fraction of sleep pressure caffeine can mask. It is not guessed. Drake et al. (2013) gave
400 mg of caffeine 0, 3 or 6 h before habitual bedtime in a double-blind,
placebo-controlled crossover study (n = 12), measuring sleep with a diary and with a
validated single-channel-EEG headband. (The study did not perform polysomnography; it
says so explicitly, and we state it because the distinction matters.) Even the 6-hour
dose cut objectively measured sleep by more than an hour. Bisection against that single
point, with a conservative 60 min target, yields **E_max = 0.32**.

## Findings

Two things are worth separating, because they fare differently.

The **mechanism** — that caffeine blocks the receptor rather than clearing the molecule,
so felt pressure and true pressure come apart — is textbook pharmacology, and it is what
the app shows you. Nothing below touches it.

The **quantities** the model puts on that mechanism are a different matter, and we tested
them hard enough to break them. What follows reports the breaks first.

**The model's main prediction is contradicted by the data, and that is the finding
we lead with.** E_max was fitted only to the 6-hour condition, so the shape across the
three timings is a genuine prediction. We checked it against the paper's own tables:

| 400 mg taken | model | Drake, headband (Table 3) | Drake, diary (Table 2) |
|---|---|---|---|
| at bedtime | 90 min | 64.8 min | 54 min |
| 3 h before | 74 min | 68.4 min | 63 min |
| 6 h before | 59 min | **70.8 min** | 41 min |

Somnowl predicts that a dose nearer bedtime costs more sleep. **Drake measured no
gradient at all** — every condition cost 1.1–1.2 h, and the paper states that the three
times "did not produce differential sleep disruption". The objective point estimates run
mildly the *other* way. Our prediction is wrong in shape while being right in magnitude
at the one point it was tuned to.

Why matters more than the fact. Somnowl ties the effect to the *instantaneous* caffeine
concentration at bedtime, so a dose 6 h earlier has decayed through more than one
half-life and must, in our model, matter less. Two candidate explanations, and we cannot
settle between them:

- **Active metabolites.** Paraxanthine is itself an adenosine antagonist with a
  comparable half-life and a later peak. We model only the parent compound, so our
  effect decays too fast. This is a concrete, testable defect with an obvious fix.
- **Statistical power.** With n = 12 and standard deviations of 1.1–1.4 h, the study
  could separate caffeine from placebo but was not powered to resolve the three timings
  against each other. No measured gradient is not proof that none exists.

**Two out-of-sample checks, both of which the model fails in the same direction.** We
predicted two studies it was never fitted to:

| study | dose | reported | Somnowl predicts |
|---|---|---|---|
| Drapeau et al. 2006 | 100 mg at 3 h + 100 mg at 1 h before bed | 25–30 min lost | **55 min** |
| Landolt et al. 1995 | 200 mg in the morning, 16 h before bed | "minimal effects" | **13 min** |

The model overpredicts both. Together with the missing gradient this is a consistent
picture rather than noise: **Somnowl is too confident about caffeine.** A user should
read its minutes as an upper bound and its direction as reliable, which is what the
documentation now tells them. Both measured values are quoted as reported in the
introduction of Drake et al. 2013; we could not obtain the primary papers, and the
figure says so.

**Everyday doses are not harmless.** A single 500 ml Club-Mate (100 mg) at 17:00 pushes
the sleep gate from 23:02 to ≈23:54 and costs ≈23 minutes of sleep.

**The counter-intuitive one.** In that scenario the model says you feel *less* tired at
18:00 (S_felt 0.44) than you did at 16:00 (S_felt 0.45) — while your true pressure has
risen from 0.45 to 0.50. The relief is entirely borrowed, and 39 % of receptors are
blocked to produce it. That inversion is the project in one line.

**The parameters were stress-tested, and that found two real limits.** Every
parameter is a population average, so we swept each across its *published*
inter-individual range, re-solving the thresholds and **re-fitting E_max from
scratch at every setting**, then predicted a dose that is not part of the
calibration (100 mg at 17:00).

| varied | published range | out-of-sample prediction | re-fitted E_max |
|---|---|---|---|
| τ_r build-up of S | 14.1–26.4 h | 23–24 min | 0.30–0.35 |
| caffeine t½ | 1.5–9.5 h | **11–26 min** | 0.23–**1.00** |
| K_i | 10–45 µM | 20–28 min | **0.23–0.55** |
| V | 0.6–0.72 L/kg | 22–23 min | 0.32–0.35 |
| body mass | 50–100 kg | 21–25 min | 0.29–0.44 |

The homeostatic side is reassuringly stable: τ_r varies by nearly a factor of two
between people and the prediction moves by one minute. But two findings are
genuine limitations we would not have seen by inspection:

- **E_max and K_i are not separately identifiable.** One calibration point
  constrains roughly their product. E_max = 0.32 means "the efficacy that makes
  K_i = 20 µM reproduce Drake", not a measured property of caffeine.
- **The calibration has a boundary of validity.** At t½ = 1.5 h — the fast end of
  the human range — *no* value of E_max reproduces Drake's result at all. Four
  half-lives have passed by bedtime, so in this model a dose 6 h before bed cannot
  cost an hour. Either such fast metabolisers were not in Drake's sample, or the
  active metabolites we do not model (paraxanthine) carry the effect. Somnowl's
  calibration therefore describes people with average or slower clearance, and for
  a fast metaboliser it overstates a late coffee — by 23 min against 11 min.

Reporting this costs us a clean story and is the most useful thing in the project:
it tells a user which part of the answer to trust.

**The range the app shows is a lower bound, and we can prove it.** Rather than put a
single minute on screen, Somnowl shows the spread across a parameter ensemble: a grid
over caffeine half-life, K_i and τ_r, with **E_max re-fitted to Drake at every member**
so the same uncertainty is not counted twice, and the 12 settings where no E_max
reproduces Drake thrown out rather than displayed. Running that ensemble over the
out-of-sample studies shows what it is worth:

| study | reported | single guess | full ensemble |
|---|---|---|---|
| Drake 2013 (the calibration point) | 60–71 min | 60 min | 59–61 min |
| Landolt 1995 | "minimal" | 13 min | 5–32 min — covers it |
| Drapeau 2006 | 25–30 min | 55 min | **45–70 min — misses it entirely** |

Against Drapeau the whole range sits above the measurement. So the range is a lower
bound on the uncertainty, not a confidence interval: the model's structural error
exceeds its parameter spread. The app's chart key says exactly that, in those words.

**Honest negative result.** We tried to infer each user's caffeine half-life from their
own log and **deliberately dropped the feature**. A logged "going to sleep" is a
lights-out time chosen by the user, not a measured sleep onset; habit, light and stress
move bedtime far more than a 5 h versus 7 h half-life would; and the thresholds are
calibrated from those same bedtimes. A few nights cannot separate these effects, so the
estimate would have been noise presented as science. It is documented as a non-result in
`SCIENCE.md` §5 rather than shipped.

## Limitations

Stated plainly, because a model whose limits are hidden is not a scientific artefact:

- S is an abstract 0–1 quantity, not a measured adenosine concentration.
- E_max is fitted to **one study** (n = 12) of light-to-moderate caffeine users, and
  it is not separately identifiable from K_i.
- **The predicted dependence on when you drink is contradicted by that same study.**
- **The range shown in the app covers parameter spread only.** Against one of the two
  out-of-sample studies the whole range still misses the measured value, so it is a
  lower bound on the uncertainty and not a confidence interval.
- **The model overpredicts both out-of-sample studies we could check.** Its minutes are
  an upper bound.
- The calibration cannot be met at the fast end of the caffeine half-life range, so
  the model overstates late-coffee effects for fast metabolisers.
- Caffeine's active metabolites, above all paraxanthine, are not modelled — our leading
  candidate for both failures above.
- One binding curve stands in for A1/A2A subtypes; adenosine competition and receptor
  up-regulation are not modelled.
- Caffeine tolerance is an optional user-set scaling of E_max — a "what if", not a fitted
  value, because no study we found gives a single dose–tolerance number.
- The circadian process is a pure sinusoid by default. An optional skewed five-harmonic
  form exists, but its coefficients were verified only in secondary sources, which the
  documentation states at the point of use.
- No light-driven phase shifts, no sleep stages, average-adult parameters.
- Somnowl measures nothing about your body. It only knows what you type.

**It is an educational model, not a medical device.** That line is in the app, the README
and the terms you accept at install.

## Execution

- **~2,900 lines of Python**, model fully separated from UI: `somnowl/model/` has no Qt
  import, so the science is testable in isolation.
- **112 automated tests**, including a regression test asserting the Drake 2013
  calibration still holds and a test proving step-size independence.
- **Ships as a real product**: a Windows installer (per-user install, no admin rights) and
  a portable .exe, both built and tested by GitHub Actions on every version tag. It is not
  code-signed, which the README says plainly rather than hiding behind the SmartScreen
  warning.
- **Fully reproducible**: `python fit_emax.py` refits the parameter, `python
  experiments.py` regenerates every figure, `python tools/make_submission_assets.py`
  rebuilds the poster and cover, `python tools/make_owl_sprites.py`
  regenerates every owl frame from one source sprite.
- **Private by construction**: no accounts, no network code, no telemetry. The log is one
  JSON file on your own disk.

## Potential impact

Caffeine is the most widely used psychoactive substance on earth and the one whose
mechanism is most widely misunderstood. "It doesn't affect me" is the standard belief.
Drake et al. measured otherwise: at 6 h before bed their objective instrument found more
than an hour of lost sleep, while the participants' own diaries registered 41 minutes and
missed statistical significance. People under-report exactly the effect this app makes
visible.

Somnowl targets exactly that gap, for the population that lives in it — students pulling
late nights. It is free, offline, private, and runs on a laptop the user already owns. It
teaches one mechanism properly rather than many vaguely, and it teaches it at the moment
of decision: when you are reaching for the 17:00 coffee, not in a chapter you read weeks
earlier.

Because the model layer is a dependency-free Python package with cited parameters and
tests, it is also reusable on its own for teaching the two-process model.

## What's next

**Model paraxanthine as a second compartment.** It is our leading explanation for both
validation failures, it is a small change to the pharmacokinetic layer, and it makes a
falsifiable prediction: a two-compartment model should flatten the timing gradient
towards what Drake measured. Then: light-driven circadian phase shifts; validating the
inertia and tolerance extensions against data instead of leaving them optional;
localisation.

## Project materials

| What | Where |
|---|---|
| Source code | https://github.com/novasophie/somnowl |
| **Full scientific write-up** | [`docs/SCIENCE.md`](SCIENCE.md) — equations, parameters, sources, validation, limitations |
| Download (Windows installer + portable) | https://github.com/novasophie/somnowl/releases/latest |
| Demo video | *(add the public video URL here)* — 2:21, with voiceover |
| **One-page poster** | [`docs/figures/submission/poster.png`](figures/submission/poster.png) — A3, methods, results, limitations, references |
| Cover image | [`docs/figures/submission/cover.png`](figures/submission/cover.png) — 1200x630 |
| Figures | `docs/figures/` — baseline, hidden pressure, Drake comparison, the 3 a.m. night, **the sensitivity analysis, the out-of-sample validation** |
| Calibration script | `fit_emax.py` |
| Ensemble behind every range | `tools/fit_ensemble.py` → `somnowl/model/ensemble.py`, re-checked in CI |
| Test suite | `tests/` (126 tests) |

## References

1. Borbély AA (1982). A two process model of sleep regulation. *Human Neurobiology* 1:195–204.
2. Daan S, Beersma DGM, Borbély AA (1984). Timing of human sleep: recovery process gated by a circadian pacemaker. *Am J Physiol* 246:R161–R178.
3. Drake C, Roehrs T, Shambroom J, Roth T (2013). Caffeine effects on sleep taken 0, 3, or 6 hours before going to bed. *J Clin Sleep Med* 9(11):1195–1200.
4. Fredholm BB, IJzerman AP, Jacobson KA, Linden J, Müller CE (2011). IUPHAR LXXXI. Nomenclature and classification of adenosine receptors: an update. *Pharmacol Rev* 63(1):1–34.
5. Seng KY et al. (2009). Population pharmacokinetics of caffeine in healthy male adults. *J Clin Pharm Ther* 34(1):103–114.
6. Lelo A, Birkett DJ, Robson RA, Miners JO (1986). Comparative pharmacokinetics of caffeine and its primary demethylated metabolites. *Br J Clin Pharmacol* 22(2):177–182.
7. Institute of Medicine (2001). *Caffeine for the Sustainment of Mental Task Performance.*
8. Sasaki S et al. (2021). PBPK models of caffeine and paraxanthine. *J Pharm Health Care Sci* 7.
9. Rusterholz T, Dürr R, Achermann P (2010). Inter-individual differences in the dynamics of sleep homeostasis. *Sleep* 33(4):491–498.
10. Achermann P, Werth E, Dijk DJ, Borbély AA (1995). Time course of sleep inertia after nighttime and daytime sleep episodes. *Arch Ital Biol* 134(1):109–119.
11. Jewett ME et al. (1999). Time course of sleep inertia dissipation in human performance and alertness. *J Sleep Res* 8(1):1–8.
12. Bonnet MH, Arand DL (1992). Caffeine use as a model of acute and chronic insomnia. *Sleep* 15(6).
13. Weibel J et al. (2021). The impact of daily caffeine intake on nighttime sleep in young adult men. *Sci Rep* 11.
14. Drapeau C, Hamel-Hébert I, Robillard R, Selmaoui B, Filipini D, Carrier J (2006). Challenging sleep in aging: 200 mg of caffeine during the evening. *J Sleep Res* 15(2):133–141.
15. Landolt HP, Werth E, Borbély AA, Dijk DJ (1995). Caffeine intake (200 mg) in the morning affects human sleep and EEG power spectra at night. *Brain Res* 675:67–74.
16. EFSA NDA Panel (2015). Scientific opinion on the safety of caffeine. *EFSA Journal* 13(5):4102. (caffeine content of drinks)

Full reference list with links: [`docs/SCIENCE.md#references`](SCIENCE.md#references).
Font: Pixelify Sans (SIL OFL 1.1). Libraries: PySide6, Matplotlib, NumPy, Pillow,
PyInstaller, pytest. Installer: Inno Setup.

## AI tool disclosure

Required by the competition rules, and given in full.

**Tool used:** Anthropic's Claude (via Claude Code), as a coding and writing assistant
throughout the project.

**What AI was used for:** implementing and refactoring the Python code from our
specifications; generating the owl's mood sprite variations from one hand-made base
sprite via a script we directed; drafting and editing documentation, including parts of
this submission text; locating and cross-checking candidate literature; and reviewing our
own code for errors.

**What we did ourselves:** the concept and the scientific framing; choosing the
two-process model and the receptor-occupancy approach; selecting every published
parameter and deciding which source to trust; designing the calibration against Drake et
al. 2013; the decision to model true versus felt pressure as separate quantities; the
decision to drop half-life inference as unsound; the product and interaction design; and
verification that every number and citation in the documentation is correct.

**Scientific-integrity note:** no data were generated, simulated or paraphrased by AI and
presented as experimental results. Every figure in this submission is computed by the
model code in this repository and reproducible with `python experiments.py`. Every
citation was checked against the source; where we could not verify something — the
per-subtype column assignment in the Fredholm table, and the skewed Process C
coefficients, which we could confirm only in secondary sources — the documentation says
so explicitly at the point where the value is used.
