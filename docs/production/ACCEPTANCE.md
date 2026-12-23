# Synthetic rehearsal and real pilot acceptance

Use synthetic ZIP only (e.g. text file with no algorithm or identifying data). Test using separately authenticated participant A/B, reviewer R, unassigned U and organizer. Never publish real research files in a portfolio.

| Step | Intended evidence |
|---|---|
| A signs in, submits archive | ID, owner, benchmark, size, hash receipt; pending |
| A repeats exact ZIP, tries bad type/oversize/late submission | clear rejection; no duplicate state |
| B and U request A URL / raw download | 404; U cannot view challenge |
| A attempts review, POST spoofed results | denied or ignored; no publication |
| R records independent synthetic evidence | reviewed; not yet ranked |
| R publishes | published; exactly one result and audit action per transition |
| Withdraw an erroneous result and re-review | prior evaluation archived, removed from rank until replacement publication |
| Repeat same transition | 409; no duplicate audit/evaluation |
| Submit second algorithm with equal accuracy, different latency | deterministic ranking; current benchmark only |
| Logout and reload | sessions restricted, data persisted |
| Backup restore on separate data store | artifact digest and published results match |
| Load test approved staging endpoint | measured p95/errors/throughput, objective SLO agreed before test |

For live pilot: ask organizer how submissions, benchmark execution and dispute resolutions currently work; record examples and agreement on definitions (dataset version, units/hardware, deadlines, scoring, tie breaks, correction and privacy). Decide on a small cohort and one real authorized use case. Record consent and scope outside public repo.

Baseline vs pilot measures: median submission-to-review time, coordinator manual handling minutes, incomplete submissions, incorrect or disputed scores, participant completion rate, review backlog and failure rate. Record raw timestamps/counts and denominator, do not invent uplift. Anonymous feedback: what was confusing? What task became faster? What would stop adoption? Log a genuine requested change, acceptance criteria, release commit, regression tests and follow-up result. Have owner sign the acceptance record before claiming adoption; publish only sanitized aggregates and authorized screenshots.

## Acceptance record (blank)
Date, environment, commit, deployment URL (private), evaluator identity/role, data permission, actual use case, baseline measurements, pilot measurements, sample size, observed defects, requested change, follow-up release, owner approval and limitations. Leave unknowns blank.
