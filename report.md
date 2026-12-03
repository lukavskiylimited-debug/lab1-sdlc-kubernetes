# Lab 1 — The SDLC model of Kubernetes

## A · Identify the model

| Question | Answer (official source) |
|---|---|
| How often, fixed dates? | **3 minor releases a year**, each cycle about 15 weeks on a published calendar ([KEP-2572](https://github.com/kubernetes/enhancements/tree/master/keps/sig-release/2572-release-cadence)). Patch releases are monthly ([patch releases](https://kubernetes.io/releases/patch-releases/)). |
| Stabilization? | **Yes.** Enhancements Freeze is at about week 4 and Code Freeze runs weeks 12–14, when *"only critical bug fixes are accepted"* ([release cycle](https://kubernetes.io/releases/release/)). |
| Who decides? | **SIGs, through KEPs** (consensus in a SIG plus a production-readiness review). The **Release Team** enforces the freezes and the exceptions ([enhancements](https://github.com/kubernetes/enhancements/blob/master/README.md)). |

**Model:** a time-boxed **release train**: the date is fixed and the scope flexes. It adds a plan-driven **stabilization phase** (the freezes), **incremental feature graduation** (alpha → beta → stable behind feature gates), **decentralized governance** (SIGs and KEPs) and **maintenance branches** (the 3 most recent minors, about 14 months each).

## B · Check it against the data

`python3 labs/lab1/pr_flow.py kubernetes/kubernetes --days 90 --exclude-bots` ([command](data/command.txt), [data](data/prs.csv), [metrics](data/metrics.json)). The window is 2026-09-04 → 2026-12-03, with 3,839 PRs.

| Merged PRs per week | Open PRs (WIP) per day |
|---|---|
| ![throughput](data/charts/throughput_weekly.svg) | ![wip](data/charts/wip_daily.svg) |

1. **Throughput follows the train.** The mean is 110.9 a week, with a CV of **0.41**. In the five weeks before the 1.38 Code Freeze the mean was **151**. After the freeze started on 2026-11-17 ([schedule](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.38/README.md)) it fell to **65** and then **13**.
2. **Time in system is heavy-tailed.** For merged PRs it is p50 **4.7 d**, p85 **37.3 d**, p95 **98.9 d**. **30%** of departures (607 of 2,013) were closed without merging.
3. **WIP grows and ages.** Open PRs rose from **1,182 to 1,428**. The median age is **74.7 d**, and **630** open PRs are older than 90 days.

**Little's law:** L = **1,305.6** but λ·W = 22.37/d × 44.58 d = **997.2**, a ratio of 1.31. **The broken condition is stability.** Arrivals (25.1/d) exceed departures (22.4/d), so WIP grew by 246. W also counts only PRs that left, so it misses the old open ones. The train controls *when* PRs merge but sets no WIP limit.

## C · Choose a model — S1, an insulin dose calculator

**Top risks:**
- **R1 · A wrong dose reaches a patient.** Causes include mixed units, rounding errors and insulin-on-board errors.
- **R2 · The clinical rules are misunderstood.** This applies to the ratios, the maximum bolus and the targets. Found late, the error forces rework of verified code.

**Five factors:** criticality is life-threatening, so plan-driven. Dynamism is low (the formula is stable), so plan-driven. Size is a small team, which points to agile. Personnel must include domain experts and an independent verifier, so plan-driven. The culture is regulated and needs audits, so plan-driven.

**Model: a V-model following IEC 62304**, with these elements added:
1. ISO 14971 hazards turned into numbered safety requirements.
2. Hazard → requirement → test traceability generated on every build.
3. Short clinician-prototype iterations for the UI and the rules only, against R2.
4. Independent verification of the dose module, with 100% branch coverage and tests at the clinical limits, against R1.
5. A verification freeze, plus change control for anything changed after it.

**Why not Scrum or a release train:** a time-box flexes the *scope* to keep the *date*. An unfinished safety mitigation cannot slip to the next train, and the date creates pressure exactly at verification time. Part B shows that rush: 151 merges a week before freeze against a mean of 111. Agile's adaptability buys little when dynamism is low, so element 3 keeps it only where it pays.

**Measure:** **escaped dose-logic defects = 0**. These are defects found after the verification freeze, tracked by a `dose-logic` tag. The release gate also requires 100% of hazard requirements to have a passing test.
