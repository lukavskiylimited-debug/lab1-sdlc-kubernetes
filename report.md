# Lab 1 — The SDLC model of Kubernetes (kubernetes/kubernetes)

## A · Identify the model (from official pages)

| Question | Answer | Source |
|---|---|---|
| How often, on fixed dates? | **3 minor releases a year**, each a cycle of about 15 weeks with a published calendar. The cadence moved from 4 to 3 releases a year in KEP-2572 (adopted from 1.22, stable since 1.26). **Patch releases are monthly**, with a cherry-pick deadline about 2 days before each. As of 2026-12-03 the latest releases are 1.37.3, 1.36.7 and 1.35.11, all patched on 2026-11-25. | [KEP-2572](https://github.com/kubernetes/enhancements/tree/master/keps/sig-release/2572-release-cadence) · [patch releases](https://kubernetes.io/releases/patch-releases/) · [releases](https://kubernetes.io/releases/) |
| Stabilization period? | **Yes.** Enhancements Freeze comes about 4 weeks into the cycle. Code Freeze runs from about week 12 for about 2 weeks, and *"only critical bug fixes are accepted"* during it. Unfinished enhancements are pruned. The release page describes it as Normal Dev (weeks 1–11), then Code Freeze (weeks 12–14), then Post-Release. | [release cycle](https://kubernetes.io/releases/release/) |
| Who decides what goes in? | **SIGs propose work through KEPs.** A KEP is filed once there is consensus in at least one SIG, carries a `sig/*` label and needs a production-readiness review. The **Release Team** (Enhancements Lead, Release Managers) tracks KEPs, enforces the freezes and runs the exception process. Release Managers approve cherry-picks. | [enhancements README](https://github.com/kubernetes/enhancements/blob/master/README.md) · [release cycle](https://kubernetes.io/releases/release/) |

**The model** is a **time-boxed release train**: the date is fixed and the scope flexes. It combines these elements:

1. **Fixed-cadence iterations**: three cycles of about 15 weeks a year.
2. **A plan-driven stabilization phase**: Enhancements Freeze, then Code Freeze, then pruning and release.
3. **Incremental, evolutionary feature delivery**: features graduate through alpha → beta → stable behind feature gates, which takes about 9–12 months.
4. **Decentralized governance**: SIGs own the work through KEPs, and the Release Team enforces gates and exceptions.
5. **Maintenance branches**: the 3 most recent minor versions are supported for about 14 months each, with monthly patches.

## B · Check it against the data

The command is in [`data/command.txt`](data/command.txt): `python3 labs/lab1/pr_flow.py kubernetes/kubernetes --days 90 --exclude-bots`. It covers the window 2026-09-04 → 2026-12-03 and produced 3,839 PRs after removing 1 bot PR. The data is in [`prs.csv`](data/prs.csv) and [`metrics.json`](data/metrics.json).

| Throughput (merged PRs/week) | WIP (open PRs, daily) |
|---|---|
| ![throughput](data/charts/throughput_weekly.svg) | ![wip](data/charts/wip_daily.svg) |

**Three observations:**

1. **Throughput follows the release train.** The mean is **110.9** merged PRs a week, with a standard deviation of 45.1, so **CV = 0.41**, and a range of 13–188. In the five weeks before Code Freeze (Oct 15 – Nov 12) the mean was **151**. The 1.38 Code Freeze started on 2026-11-17 ([schedule](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.38/README.md)), and throughput then fell to **65** and **13**. The last week also contains US Thanksgiving. The variation is the model's freeze, not noise.
2. **Time in system is heavy-tailed.** For merged PRs it is **p50 4.7 d, p85 37.3 d, p95 98.9 d**, and the mean of 23.3 d is 5 times the median. Counting every closed PR, p95 is **218.7 d**. **607 of 2,013** departures (30%) were closed without merging.
3. **WIP is large, growing and old.** The number of open PRs rose from **1,182 to 1,428** (+21%). Their median age is **74.7 d** (p85 198 d). **630** open PRs (44%) are older than 90 days, and **56** are older than a year. Arrivals ran at **25.1/day**, departures at **22.4/day**.

**Little's law, L = λ·W:**
- L, the average WIP, is **1,305.6**.
- λ, the departure rate, is **22.37/day**.
- W, the mean time in system of closed PRs, is **44.58 d**.
- λ·W = **997.2**, so L/(λ·W) = **1.31**. The law fails by 31%.

**The broken condition is stability, or flow conservation.** The law assumes that arrivals equal departures over the window and that WIP starts and ends at the same level. Here λ_in exceeds λ_out (25.1 vs 22.4 a day), and WIP grew by 246. W is also measured only on PRs that left. The 630 PRs older than 90 days that are still open never enter W, so W is too small.

The release train controls *when* things merge, but it has **no WIP limit**. Old PRs pile up, and 30% of what leaves the queue is abandoned rather than merged.

## C · Choose a model — S1, an insulin dose calculator

**The two top risks:**
- **R1 · A wrong dose reaches a patient.** A unit mix-up (mg/dL vs mmol/L), a rounding error or an insulin-on-board error can cause hypo- or hyperglycaemia. That is a safety hazard, software class C under IEC 62304.
- **R2 · The clinical rules are misunderstood.** Correction factor, carb ratio, maximum bolus and target ranges are ambiguous until clinicians validate them. Found late, the error forces rework of verified code.

**The five factors** (Boehm & Turner):

| Factor | S1 | Points to |
|---|---|---|
| Criticality | Loss of life is possible | Plan-driven |
| Dynamism | Low: the dose formula is stable, only the UI changes | Plan-driven |
| Size | Small team (~5–8), small codebase | Agile |
| Personnel | Needs domain experts and an independent verifier | Plan-driven |
| Culture | Regulated: audits, a documented design history | Plan-driven |

**The model: a V-model** following the IEC 62304 lifecycle, with these elements added:
1. **ISO 14971 hazard analysis** before the requirements. Every hazard becomes a numbered safety requirement.
2. **Bidirectional traceability**: hazard → requirement → design → test, generated from the repo on every build.
3. **Short clinician-prototype iterations for the UI and the rules only**, which mitigates R2. The spec is frozen after sign-off.
4. **Independent verification of the dose module**: 100% branch coverage and boundary tests at the clinical limits, which mitigates R1.
5. **A verification freeze and a change-control board.** Any change after the freeze re-runs the affected V-level tests.

**Why not the obvious alternative**, Scrum or the release train from part B:
- A time-box fixes the *date* and flexes the *scope*. An unfinished safety mitigation cannot "slip to the next train", and the date creates pressure exactly at verification time. Kubernetes shows this rush: **151** merges a week just before freeze, against a mean of **111**.
- Kubernetes can absorb a 30% abandon rate and old WIP. A dose calculator cannot ship half-verified work.
- Agile's main advantage, adapting to high dynamism, buys little here because dynamism is low. Element 3 keeps agile where it pays: the UI and rule validation.

**The measurable check: escaped dose-logic defects = 0.** These are defects in dose calculation found *after* the verification freeze, in clinical validation or in the field. They are tracked by a `dose-logic` tag in the issue tracker. The release gate also requires **100% of hazard-derived requirements to have a passing test** in the trace matrix. Any escaped defect means the V's left side (requirements and hazards) failed and must be revisited.
