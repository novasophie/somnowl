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
| V | 0.6 L/kg × body mass | typical volume of distribution |
| F | 1 | oral caffeine is essentially fully absorbed |

Check: 100 mg in a 60 kg person peaks at ≈2.6 mg/L (≈13 µM).

## 3. Caffeine: what it does to the brain

Caffeine is a competitive **antagonist at adenosine A1 and A2A receptors**.
It doesn't remove adenosine; it stops you from sensing it. Somnowl models
this as:

occupancy = c / (c + K_i) &nbsp;&nbsp; (c in µM, K_i = 20 µM)

S_felt = S · (1 − E_max · occupancy)

* **Process S itself is untouched.** The true pressure keeps building, and
  the gap S − S_felt (the owl's amber halo) is the "hidden" pressure that
  returns as caffeine is eliminated.
* Sleep onset uses **felt** pressure (S_felt reaching H), so caffeine delays sleep.

**E_max is fitted to experimental data.** Drake et al. (2013) gave 400 mg
caffeine 0, 3 or 6 h before habitual bedtime in a blinded crossover study.
Even at 6 h, objectively measured total sleep fell by more than 1 h. Bisection
on E_max (`fit_emax.py`) gives **E_max = 0.32**. The model then also predicts
the study's direction, without being fitted to it: the closer to bedtime, the
more sleep is lost (90 / 74 / 59 min for 0 / 3 / 6 h; figure 3).

## 4. Results (figures in `docs/figures/`)

1. **Baseline**: S rises during the day, meets the sleep gate at 23:00, and
   drains overnight to the wake gate at 07:00.
2. **Club-Mate at 17:00 (100 mg)**: felt pressure drops after the drink while
   true pressure keeps rising. The sleep gate is reached ~53 min later, and
   the model predicts ~23 min less total sleep when waking is free.
3. **Drake 2013 comparison**: model predictions for 400 mg at 0/3/6 h.
4. **The 3 AM owl**: energy drink at 22:00, bed at 03:00, alarm at 07:00. The
   next day starts with much higher pressure than after a normal night, and
   it takes another full night to recover.

## 5. Limitations (honest list)

* Process S is an abstract quantity (0–1), not a measured adenosine concentration.
* No caffeine **tolerance** or receptor up-regulation in habitual users.
* A single receptor-binding curve stands in for A1/A2A subtypes, and adenosine
  competition is ignored.
* E_max is fitted to one study (n = 12).
* The circadian process is a pure sinusoid. Daan et al. used a skewed one.
  Light exposure and phase shifts aren't modelled.
* No sleep inertia, naps, or sleep stages (REM/NREM).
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
* EFSA NDA Panel (2015). Scientific opinion on the safety of caffeine. *EFSA Journal* 13(5):4102.

> TODO before submitting: check the K_i value and the 0.6 L/kg volume against
> a primary source (e.g. Fredholm et al. 1999, *Pharmacol Rev* 51:83) and add
> the citation here.
