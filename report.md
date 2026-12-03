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
