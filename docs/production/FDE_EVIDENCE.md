# Forward Deployed Engineer evidence map
Target: [Crimson Education Forward Deployed Engineer](https://jobs.crimsoneducation.org/jobs/8020267-forward-deployed-engineer), checked 2026-12-23. Similar workflow/FDE roles emphasize discovery through deployment and real usage. This is a role competency mapping, not misrepresentation of hiring eligibility.

| Expectation | Artifact / demonstration | Verified vs outstanding |
|---|---|---|
| Full stack, engineering fundamentals, APIs/databases | Django domain models, migrations, responsive UI, scoped JSON endpoint, integration suite | code and local tests; PostgreSQL/CI status must be checked |
| Translate unclear user needs | explicit actor and benchmark workflow, deadline, review/publish rules | assumptions chosen from legacy code; confirm with researcher and coordinator |
| Rapidly prototype/validate | invite-only synthetic scenario, negative cases, browser test | actual browser/CI evidence must be observed |
| Secure and reliable software | scoped roles, file isolation, no code execution, audit trail, health checks, release runbook | threat/restore/load/host test before live release |
| End-to-end implementation and deployment | Compose, Gunicorn, TLS reverse proxy, documented promotion and rollback | actual live host, TLS, operational acceptance still outstanding |
| Customer empathy / feedback iteration | acceptance protocol with baseline metrics and one post-pilot change | needs actual authorized users and feedback; no invented interviews |
| Cross-functional collaboration / product judgment | tradeoff: reviewer-attested evidence to avoid unsafe execution; benchmark version consistency | validate with benchmark owner; employer may require different semantics |
| AI agents/evaluation (plus) | pair this research system with AI Deal Scoping Assistant synthetic evidence-linked intake/review/export pilot | no live AI in this platform; never claim model or production AI adoption |
| Communication / ownership | audit, runbook, acceptance decision, transparent evidence boundary | verify Fred's own historical contribution and show an actual feedback-driven change |

Suggested demo: sign in participant, submit synthetic artifact with digest, prove outsider denied, reviewer records external benchmark, publish, see ranked JSON/UI. Explain the production safety tradeoff and what validation is and isn't evidence. Do not claim the institution deployed or adopted this version. For actual rollout, capture deployment record, 1–3 approved real users, review before/after measurements, feedback-to-release trace, and owner sign-off. Use a single real case rather than another feature-only mock.
