# The science behind Somnowl

Somnowl is a desktop owl driven by a computational model of sleep regulation
with caffeine pharmacology. This document lists every equation, every
parameter and where it comes from, and what the model deliberately ignores.

## 1. Sleep pressure: the two-process model

Borbély's two-process model (Borbély 1982; Daan, Beersma & Borbély 1984)
explains sleep timing as the interaction of:

* **Process S**, homeostatic sleep pressure. Its physiological correlate is
  EEG slow-wave activity in NREM sleep; at the molecular level, extracellular
  **adenosine** is one of the best-studied candidates for signalling it.
* **Process C**, a ~24 h circadian rhythm set by the suprachiasmatic nucleus.

| | equation |
|---|---|
| awake | S(t+Δt) = 1 − (1 − S(t))·e^(−Δt/τ_r) |
| asleep | S(t+Δt) = S(t)·e^(−Δt/τ_d) |
| circadian | C(t) = sin(2π(t − φ)/24) |
| sleep gate | H(t) = H₀ + a·C(t) |
| wake gate | L(t) = L₀ + a·C(t) |

You fall asleep when S reaches H, and wake when it falls to L.

| parameter | value | source |
|---|---|---|
| τ_r (build-up) | 18.18 h | Daan et al. 1984 |
| τ_d (dissipation) | 4.2 h | Daan et al. 1984 |
| a (circadian amplitude) | 0.12 | Daan et al. 1984 |
| φ (phase) | 11 h → C minimum ≈ 05:00 | chosen to sit near the core-body-temperature minimum |
| H₀, L₀ | 0.624, 0.197 | **calibrated**: solved analytically so that sleeping 23:00–07:00 is a stable cycle (`calibrate()`). Users can set their own usual times. |

Because both exponentials are solved exactly, the simulation doesn't depend on
the step size (tested in `tests/test_model.py`).

Individual time constants vary a lot (Rusterholz et al. 2010 report
14.1–26.4 h for build-up), so the values here describe an average person.

## 2. Caffeine: pharmacokinetics

One-compartment model with first-order absorption and elimination. Population
data are best described this way (Seng et al. 2009):

C(t) = F·D·k_a / (V·(k_a − k_e)) · (e^(−k_e·t) − e^(−k_a·t)), with k_e = ln2 / t½

| parameter | value | source |
|---|---|---|
| t½ | 5 h (adjustable 1.5–12 h) | mean ≈5 h, range ≈1.5–9.5 h (IOM 2001, *Caffeine for the Sustainment of Mental Task Performance*) |
| k_a | 4.94 h⁻¹ | PBPK model, Sasaki et al. 2021 → peak ≈45 min, inside the reported 15–120 min |
| V | 0.6 L/kg × body mass | measured V_ss 0.63–0.72 L/kg (Lelo et al. 1986); IOM 2001 gives 0.7 L/kg. 0.6 sits slightly low, so modelled concentrations run ≈5–20 % high |
| F | 1 | oral caffeine is essentially fully absorbed |

Check: 100 mg in a 60 kg person peaks at ≈2.5 mg/L (≈13 µM) after ≈45 min.

## 3. Caffeine: what it does to the brain

Caffeine is a competitive **antagonist at adenosine A1 and A2A receptors**.
It doesn't remove adenosine; it stops you from sensing it. Somnowl models
this as:

occupancy = c / (c + K_i) &nbsp;&nbsp; (c in µM, K_i = 20 µM)

S_felt = S · (1 − E_max · occupancy)

**Where K_i = 20 µM comes from.** Caffeine binds all four adenosine receptor
subtypes with micromolar affinity. The IUPHAR receptor-classification review
(Fredholm et al. 2011, *Pharmacol Rev* 63:1–34, Table 4, "Adenosine receptor
affinities of antagonists") lists K_i values for caffeine at **human** receptors
between ≈9.6 µM and ≈45 µM, depending on subtype and study. Rat values run
higher, up to >100 µM. One effective K_i of 20 µM sits inside the human range.
It is a single stand-in for several subtypes, not a measured value for any one
of them. (We could not open the older Fredholm et al. 1999 review, *Pharmacol
Rev* 51:83, to check its table, so it is not cited for this number.)

* **Process S itself is untouched.** The true pressure keeps building, and
  the gap S − S_felt (the owl's amber halo) is the "hidden" pressure that
  returns as caffeine is eliminated.
* Sleep onset uses **felt** pressure (S_felt reaching H), so caffeine delays sleep.

**E_max is fitted to experimental data.** Drake et al. (2013) gave 400 mg
caffeine 0, 3 or 6 h before habitual bedtime in a double-blind, placebo-controlled
crossover study (n = 12). Sleep was measured with a sleep diary and, objectively,
with a validated single-channel-EEG headband. **The study did not perform
polysomnography** — it says so explicitly. Even at 6 h, objectively measured total
sleep fell by more than 1 h. Bisection on E_max (`fit_emax.py`) against a
conservative 60 min target gives **E_max = 0.32**.

**The model gets the timing gradient wrong, and we say so.** This is the most
important honest finding in the project, so it is stated before any success.

| 400 mg taken | model | Drake, headband (Table 3) | Drake, diary (Table 2) |
|---|---|---|---|
| at bedtime | 90 min | 64.8 min | 54 min |
| 3 h before | 74 min | 68.4 min | 63 min |
| 6 h before | 59 min | **70.8 min** | 41 min |

The model predicts that a dose closer to bedtime costs more sleep. **Drake measured
no such gradient**: all three conditions reduced total sleep by 1.1–1.2 h, and the
paper states that the three caffeine times "did not produce differential sleep
disruption". The objective point estimates in fact run the other way.

Why the model is wrong here is informative. Somnowl couples the effect to the
*instantaneous* caffeine concentration at bedtime, so a dose 6 h earlier has
decayed through more than one half-life and must matter less. Reality appears far
less time-dependent. Two candidate explanations, neither of which we can settle:

* **Active metabolites.** Paraxanthine, caffeine's main metabolite, is itself an
  adenosine antagonist with a comparable half-life, and it peaks hours after the
  dose. Somnowl models only the parent compound, so it clears the effect too fast.
* **Power.** With n = 12 and standard deviations of 1.1–1.4 h on total sleep time,
  this study could detect caffeine against placebo but was not powered to resolve
  differences between the three timings. Absence of a measured gradient is not
  proof that none exists.

We fit E_max to the 6 h condition with a 60 min target, while the measured point
estimate there was 70.8 min. The fit is therefore deliberately conservative; see
section 5c for why we did not raise it.

## 4. Results (figures in `docs/figures/`)

1. **Baseline**: S rises during the day, meets the sleep gate at 23:00, and
   drains overnight to the wake gate at 07:00.
2. **Club-Mate at 17:00 (100 mg)**: felt pressure drops after the drink while
   true pressure keeps rising. The sleep gate is reached ~53 min later, and
   the model predicts ~23 min less total sleep when waking is free. (This figure
   runs free from a steady-state start. Driven from a logged night instead, as
   the app does it, the same scenario gives 52 min: the gate falls at 23:02
   without the drink and 23:54 with it. The one-minute difference comes from the
   two starting conditions, not from an error in either.)
3. **Drake 2013 comparison**: model predictions for 400 mg at 0/3/6 h against
   what the study actually measured, by both of its instruments. The model's
   gradient is not in the data (section 3).
4. **The 3 AM owl**: energy drink at 22:00, bed at 03:00, alarm at 07:00. The
   next day starts with much higher pressure than after a normal night, and
   it takes another full night to recover.
5. **Sensitivity**: how far the published parameter ranges move an out-of-sample
   prediction, re-fitting E_max at every setting (section 5b).
6. **Out-of-sample validation**: Drapeau 2006 and Landolt 1995 (section 5c).

## 5. Extensions: naps, sleep inertia, tolerance, skewed C, personal schedule

Everything in this section is either a direct consequence of the equations
above (naps) or **optional and off by default**. Figures 1–4 and the Drake
calibration don't change (tested).

**Naps.** A nap is just a short sleep entry in the log. While it lasts, S
decays with the same τ_d = 4.2 h, so a 20-min nap keeps e^(−(1/3)/4.2) ≈ 92 %
of the pressure. At 14:00 on a normal day (S ≈ 0.38) that is a drop of ≈0.03:
a dent, not a night. The gates H and L depend only on clock time, so a nap
doesn't shift them. Sleeps shorter than 2 h (`store.NAP_MAX_H`, our own
convention) are ignored when the usual schedule is suggested (see below).

**Sleep inertia.** Grogginess right after waking, kept as a separate
`State.inertia` field that **does not change S, S_felt or drowsiness**, so it
never moves the sleep/wake gates. The engine and owl don't use it yet; it is
only exposed so the UI can show it later:

inertia(t) = e^(−(t − t_wake)/τ_i), with τ_i = 0.45 h

This is a relative index: 1 at waking, 1/e after τ_i. It is not a measured
quantity. Achermann et al. (1995) found self-rated alertness recovered
exponentially with τ ≈ 0.45 h after both night-time and daytime sleep (reaction
time ≈ 0.3 h). Jewett et al. (1999) found slower recovery after 8 h of sleep
(τ = 0.67 h for subjective alertness, 1.17 h for cognitive performance; 2–4 h to
reach the asymptote). We use the Achermann value. It's adjustable as
`SleepParams.inertia_tau`. The amplitude is the same after a nap as after a
night, which is a simplification.

**Caffeine tolerance (setting `caffeine_tolerance`, default 0).** The fraction
of caffeine's effect lost by a habitual user: E_max,eff = E_max · (1 − tolerance).
Tolerance is real but only partial, and **no study gives a single number** we
could fit:
* Bonnet & Arand (1992) gave caffeine for a week and saw only "some adaptation"
  of its effects on sleep efficiency and daytime sleep latency.
* Weibel et al. (2021) gave regular consumers (~450 mg/day) daytime caffeine.
  Polysomnographic total sleep, latency and architecture did not differ from
  placebo or withdrawal. That is a null result, not an effect size.
* Drake et al. (2013), our calibration study, recruited light-to-moderate users
  (mean baseline 115 ± 169 mg/day; > 5 drinks/day excluded). So E_max = 0.32
  describes light users, and heavier users would plausibly sit lower.

The Settings field "Habitual caffeine use" is therefore a "what if" (0–0.9). For example, tolerance 0.5 turns
the Drake scenario's 59 min sleep loss into 29 min. S itself is never changed.

**Skewed circadian process (setting `skewed_circadian`, default off).**
Daan et al. (1984) used a skewed rather than a pure sine for Process C.
Somnowl offers the five-harmonic skewed form used in two-process alertness
models:

C(t) = Σ_{k=1..5} a_k · sin(k · 2π(t − φ)/24), a = (0.97, 0.22, 0.07, 0.03, 0.001)

We verified these coefficients only in secondary sources (alertness-prediction
papers building on the two-process model, e.g. *Sleep* 2025 48(11):zsaf149).
We could not check them in Daan et al. (1984) itself. With the option on,
`calibrate()` re-solves H₀/L₀ (0.624/0.213 for 23:00–07:00), so the usual
schedule is still a stable cycle (tested). The default stays the pure
sinusoid, so all published numbers above are unchanged. E_max was fitted with
the sinusoid and is not refitted, so with the skewed form on the Drake scenario
gives ≈51 min of sleep loss instead of 59.

**Personal schedule suggestion (`Log.suggest_schedule()`).** With ≥3 logged
main nights (≥2 h, finished), it suggests the median bedtime and wake time of
the last 14. The "Use my logged schedule" button in Settings fills them in;
nothing changes until the user saves. It does **not** infer a
caffeine half-life from sleep onset. We decided this isn't well-founded. A
logged "going to sleep" is a lights-out time chosen by the user, not a
measured sleep onset. The thresholds H₀/L₀ are calibrated from those same
bedtimes. Habit, light and stress move bedtime far more than a 5 h vs 7 h
half-life would. A few nights can't separate these, so a half-life
suggestion would be noise dressed up as science.

## 5b. How much do the parameters matter? (sensitivity analysis)

Every parameter above is a population average, and several have a published
inter-individual spread far wider than the average suggests. So: **how much does
the model's answer depend on them?**

`experiments.py` → `fig5_sensitivity` answers this without cheating. For each
parameter it takes the published range, and at every setting it **re-solves H₀/L₀
and re-fits E_max to Drake 2013 from scratch**, then predicts a dose that was never
part of the calibration: 100 mg at 17:00. What moves is therefore a genuine
out-of-sample prediction, not the fitted point.

![sensitivity](figures/5_sensitivity.png)

| varied | published range | out-of-sample prediction | re-fitted E_max |
|---|---|---|---|
| τ_r build-up of S | 14.1–26.4 h (Rusterholz 2010) | 23–24 min | 0.30–0.35 |
| caffeine t½ | 1.5–9.5 h (IOM 2001) | **11–26 min** | 0.23–**1.00** |
| K_i | 10–45 µM (Fredholm 2011) | 20–28 min | **0.23–0.55** |
| V | 0.6–0.72 L/kg (Lelo 1986, IOM 2001) | 22–23 min | 0.32–0.35 |
| body mass | 50–100 kg | 21–25 min | 0.29–0.44 |

Three things come out of this, and two of them are limitations we would not have
found by inspection.

**1. The prediction is robust to the sleep parameters.** τ_r varies by nearly a
factor of two between people, and the everyday prediction moves by one minute. The
homeostatic side of the model is not where the uncertainty lives.

**2. E_max and K_i are not separately identifiable.** Moving K_i across its
published range pulls the re-fitted E_max from 0.23 to 0.55 while the prediction
changes by only 8 minutes. One calibration point constrains roughly the *product*
of affinity and efficacy, not each on its own. E_max = 0.32 should therefore be
read as "the value that makes K_i = 20 µM reproduce Drake", not as a measured
property of caffeine.

**3. The calibration has a boundary of validity.** At t½ = 1.5 h, the fast end of
the human range, **no value of E_max reproduces Drake's result at all** — the
bisection runs into its upper bound (the amber markers). With caffeine cleared
that quickly, four half-lives have passed by bedtime and 400 mg taken 6 h earlier
simply cannot cost an hour of sleep in this model. Either such fast metabolisers
were not represented in Drake's sample, or something the model omits (active
metabolites such as paraxanthine, which Somnowl does not model) carries the effect.
**Somnowl's calibration describes people with roughly average or slower caffeine
clearance.** For a fast metaboliser the app will overstate the effect of a late
coffee, and the figure says by how much: 23 min predicted against 11 min.

## 5c. Out-of-sample validation against two further studies

A model fitted to one point and tested on that same point has not been tested. We
therefore predicted two studies Somnowl was never calibrated to. Both are cited in
the introduction of Drake et al. 2013, and **the values below are as Drake reports
them; we were not able to obtain the primary papers**, so treat them as indicative.

![external validation](figures/6_external_validation.png)

| study | dose | reported | Somnowl predicts |
|---|---|---|---|
| Drapeau et al. 2006 | 100 mg 3 h + 100 mg 1 h before bed | 25–30 min less sleep | **55 min** |
| Landolt et al. 1995 | 200 mg in the morning, 16 h before bed | "minimal effects" | **13 min** |

The model overpredicts both, in the same direction, by roughly a factor of two for
Drapeau. Combined with the missing timing gradient in section 3, the pattern is
consistent rather than random: **Somnowl overstates how much caffeine costs you.**
Its minutes are best read as an upper bound.

**Why we did not re-fit E_max upward.** The measured 6 h reduction is 70.8 min, not
the 60 min we calibrate to. Re-fitting to 70.8 gives E_max = 0.379 and raises the
everyday prediction from 23 to 27 min and the Drapeau prediction from 55 to 66 min.
Since the model already overpredicts every out-of-sample case, fitting it to the
larger target would make it worse where it can be checked, in exchange for accuracy
at the single point it is anchored to. We keep the conservative 60 min target and
state the measured value here. That is a judgement call, and this paragraph exists
so a reader can disagree with it.

## 5d. What the app shows: a range, not a number

Sections 5b and 5c establish that a single predicted minute is not something
this model can honestly produce. So the app does not show one. Every time
Somnowl names a moment — when the sleep gate opens, when caffeine drops below
10%, how much pressure is hidden right now — it shows the **range over a
parameter ensemble**, with the single best guess demoted to a footnote.

**How the ensemble is built** (`tools/fit_ensemble.py` → `somnowl/model/ensemble.py`):

- A grid over three parameters: caffeine half-life (1.5–9.5 h), K_i (10–45 µM)
  and τ_r (14.1–26.4 h).

  τ_r is in that list even though 5b found it barely matters, and the apparent
  contradiction is worth spelling out, because the two sections measure
  different things. 5b measures **total sleep lost**, which τ_r moves by one
  minute. The app shows **when the gate opens**, and τ_r moves that by 17
  minutes: across its published range the same 100 mg at 17:00 delays the gate
  by 44 to 60 min. The two agree, because a later gate is partly paid back by a
  later wake. A quantity being robust is a claim about that quantity, not about
  the model.
- At **every** grid point, H₀/L₀ are re-solved and **E_max is re-fitted to Drake
  2013 from scratch**. This is not optional. Because E_max and K_i are not
  separately identifiable (5b, finding 2), a range built without re-fitting
  would count the same uncertainty twice and come out far too wide.
- Of the 45 settings, **12 are discarded**: at those, no value of E_max
  reproduces Drake at all (5b, finding 3). A bisection that runs into its own
  bound returns a boundary, not a fit, and a boundary is not a prediction. Nine
  of them sit at the fastest half-life in the range (1.5 h); the other three
  pair a fast 3 h half-life with the weakest affinity published (K_i = 45 µM).
  The remaining **33 members** are what a range spans.
- Body mass is deliberately *not* in the ensemble, and E_max is *not* re-fitted
  for it. The user told us their mass; a heavier person genuinely reaching a
  lower concentration is the model working, not uncertainty about it.

The ensemble is fitted offline and baked into a generated file, because one
re-fit takes about 0.4 s and the owl refreshes every 30 seconds. CI re-runs the
fit and fails if the baked table has drifted.

**What this buys.** With no caffeine on board the range collapses to about a
minute, because `calibrate()` re-solves the thresholds against the user's own
bedtime and absorbs nearly all of τ_r. Add a late 100 mg and the sleep gate
spreads over roughly half an hour. The app therefore gets *visibly* less certain
exactly when caffeine is what makes it uncertain.

**What this does not buy, and the honest test.** The range covers spread in the
parameters. It does not cover error in the model's *structure*, and we can show
that the difference matters. Running the ensemble over the two out-of-sample
studies from 5c:

| study | reported | Somnowl, single guess | Somnowl, full ensemble |
|---|---|---|---|
| Drake 2013 (the calibration point) | 60–71 min | 60 min | 59–61 min |
| Landolt 1995 | "minimal" | 13 min | 5–32 min — covers it |
| Drapeau 2006 | 25–30 min | 55 min | **45–70 min — misses it entirely** |

Against Drapeau the *whole range* sits above the measurement. So the range is a
**lower bound on the uncertainty, not a confidence interval**: it says "at least
this uncertain", and on at least one independent test the model is wrong by more
than its own range admits. The app's wording is chosen to claim no more than
that, and the chart key says so outright.

## 6. Limitations (honest list)

* Process S is an abstract quantity (0–1), not a measured adenosine concentration.
* Caffeine **tolerance** is only an optional user-set scaling of E_max
  (no published dose–tolerance curve); receptor up-regulation is not modelled.
* A single receptor-binding curve stands in for A1/A2A subtypes, and adenosine
  competition is ignored.
* E_max is fitted to one study (n = 12) of light-to-moderate caffeine users, and
  it is not separately identifiable from K_i (section 5b).
* **The predicted dependence on *when* you drink is not supported by the data**
  Somnowl is calibrated to (section 3). The direction is plausible; the size is not
  validated.
* **The model overpredicts both out-of-sample studies we could check** (section 5c).
  Read its minutes as an upper bound.
* The calibration cannot be met at the fast end of the caffeine half-life range
  (section 5b), so the model overstates late-coffee effects for fast metabolisers.
* Caffeine's active metabolites, above all paraxanthine, are not modelled. This is
  our leading candidate for the two failures above, and the most promising fix.
* The circadian process is a pure sinusoid by default (an optional skewed form
  exists, coefficients from secondary sources). Light exposure and phase
  shifts aren't modelled.
* Sleep inertia is a unitless index with one time constant and the same size
  after naps and nights; it doesn't feed into drowsiness or the gates.
* No sleep stages (REM/NREM); a nap is treated like any other sleep.
* Caffeine half-life is not inferred from the log (see section 5).
* Average adult parameters. Adolescents tend to have a later circadian phase,
  which you can approximate by setting a later usual bedtime.
* Somnowl is an educational tool, **not a medical device**.

## References

* Borbély AA (1982). A two process model of sleep regulation. *Human Neurobiology* 1:195–204.
* Daan S, Beersma DGM, Borbély AA (1984). Timing of human sleep: recovery process gated by a circadian pacemaker. *Am J Physiol* 246:R161–R178.
* Rusterholz T, Dürr R, Achermann P (2010). Inter-individual differences in the dynamics of sleep homeostasis. *Sleep* 33(4):491–498. https://pubmed.ncbi.nlm.nih.gov/20394318/
* Seng KY et al. (2009). Population pharmacokinetics of caffeine in healthy male adults using mixed-effects models. *J Clin Pharm Ther* 34(1):103–114. https://pubmed.ncbi.nlm.nih.gov/19125908/
* Institute of Medicine (2001). *Caffeine for the Sustainment of Mental Task Performance.* https://www.ncbi.nlm.nih.gov/books/NBK223808/
* Sasaki S et al. (2021). PBPK models of caffeine and paraxanthine. *J Pharm Health Care Sci* 7. https://jphcs.biomedcentral.com/articles/10.1186/s40780-021-00220-z
* Drake C, Roehrs T, Shambroom J, Roth T (2013). Caffeine effects on sleep taken 0, 3, or 6 hours before going to bed. *J Clin Sleep Med* 9(11):1195–1200. https://pmc.ncbi.nlm.nih.gov/articles/PMC3805807
* Lelo A, Birkett DJ, Robson RA, Miners JO (1986). Comparative pharmacokinetics of caffeine and its primary demethylated metabolites paraxanthine, theobromine and theophylline in man. *Br J Clin Pharmacol* 22(2):177–182. https://pubmed.ncbi.nlm.nih.gov/3756065/
* EFSA NDA Panel (2015). Scientific opinion on the safety of caffeine. *EFSA Journal* 13(5):4102.
* Fredholm BB, IJzerman AP, Jacobson KA, Linden J, Müller CE (2011). International Union of Basic and Clinical Pharmacology. LXXXI. Nomenclature and classification of adenosine receptors: an update. *Pharmacol Rev* 63(1):1–34. https://pmc.ncbi.nlm.nih.gov/articles/PMC3061413/
* Achermann P, Werth E, Dijk DJ, Borbély AA (1995). Time course of sleep inertia after nighttime and daytime sleep episodes. *Arch Ital Biol* 134(1):109–119.
* Jewett ME, Wyatt JK, Ritz-De Cecco A, Khalsa SB, Dijk DJ, Czeisler CA (1999). Time course of sleep inertia dissipation in human performance and alertness. *J Sleep Res* 8(1):1–8. https://pubmed.ncbi.nlm.nih.gov/10188130/
* Drapeau C, Hamel-Hébert I, Robillard R, Selmaoui B, Filipini D, Carrier J (2006). Challenging sleep in aging: the effects of 200 mg of caffeine during the evening in young and middle-aged moderate caffeine consumers. *J Sleep Res* 15(2):133–141. (values as reported in Drake et al. 2013; primary paper not obtained)
* Landolt HP, Werth E, Borbély AA, Dijk DJ (1995). Caffeine intake (200 mg) in the morning affects human sleep and EEG power spectra at night. *Brain Res* 675:67–74. (values as reported in Drake et al. 2013; primary paper not obtained)
* Bonnet MH, Arand DL (1992). Caffeine use as a model of acute and chronic insomnia. *Sleep* 15(6).
* Weibel J et al. (2021). The impact of daily caffeine intake on nighttime sleep in young adult men. *Sci Rep* 11. https://doi.org/10.1038/s41598-021-84088-x
* Skewed Process C coefficients as reported in: Personalized alertness prediction using video-based ocular and facial features (2025). *Sleep* 48(11):zsaf149. https://academic.oup.com/sleep/article/48/11/zsaf149/8155575 (secondary source; not checked against the original)

> K_i check done (Fredholm et al. 2011, Table 4; values read from the full text,
> per-subtype column assignment not verified). The volume of distribution is
> sourced above.
