# Live personal synthetic pilot acceptance

## Deployment and scope
- Date: 2026-12-26 (Asia/Shanghai).
- Vercel Hobby, Singapore (`sin1`), Django WSGI function. Neon Free, AWS Singapore, real PostgreSQL 18 and private S3-compatible object storage. No paid service or additional card registration was required for this route.
- Deployed commit: `8fab4f836065ccfc9d6b9e87d7682ae80f80ac0b`. Separate branch `vercel-pilot-20261226`; Docker/Render profile and original master remain untouched. CI: [51848172408](https://github.com/freddie-yu/Place_Recognition_Challenge_Platform/actions/runs/51848172408) (PostgreSQL 17 and 18, ARM64 Compose, Chromium, dependency audit and private storage simulator).
- No real institution data or genuine researcher adoption. Personal, non-commercial, invitation-gated synthetic pilot; not an institutional production SLA. ZIP maximum 3 MiB, whole request maximum 4 MiB due to Hobby function limits. No runtime code execution of submitted archives.

## Verified live
| Check | Observed result |
| --- | --- |
| Vercel build | READY, real Neon migrations, private bucket access, distinct synthetic account bootstrap, static asset build |
| HTTPS public liveness | 200 `{"status":"ok"}` |
| Authentication | Uninvited homepage and readiness 401; authorized readiness 200; participant, reviewer, outsider login with secure session cookies |
| New submission | Synthetic 165-byte ZIP, server-generated SHA-256 `f9f92bca0c8ac16077fec0e59dbdf368ab7c61cd8d977f8e45b823284256420c` |
| Authorised download | Download bytes matched SHA-256 |
| Unauthorized access | Outsider download 404; direct anonymous S3 GET 403 |
| Review workflow | Independent synthetic reviewer recorded score 93.000 and published result; owner leaderboard showed it |
| Database and storage | Live PostgreSQL row was published, matching digest and size, 3 audit events; private bucket object existed with exact 165-byte size |
| Re-deploy | Second deployment of same reviewed commit READY; stable alias resolved to second deployment; fresh authenticated download matched original hash and published leaderboard remained unchanged |

All live actions above were performed using HTTPS requests with CSRF and individual synthetic sessions. GitHub CI remains the Chromium browser evidence; the live test was protocol-level rather than a visual-browser certification.

## Real deployment issue and fix
The first Vercel build failed because libpq's implicit system CA bundle could not verify Neon's certificate. The fix pinned Mozilla's CA bundle via `certifi`, while retaining `sslmode=verify-full` and `channel_binding=require`. A second build applied Django migrations and the seed successfully. This was a genuine deployment troubleshooting cycle, not a simulated claim.

## Remaining acceptance gates
- Institutional owner and permitted real research data, independently agreed benchmark process, feedback-driven iteration, adoption and measured outcome.
- Independent encrypted off-platform cloud backup and restore drill (PostgreSQL and objects together). Prior disposable Compose restore is CI evidence only, not a recovery guarantee for the hosted project.
- Load/latency, operational alerting and uptime evidence, quota management and separate least-privilege migration/runtime DB roles. Free quotas and personal-use terms prohibit positioning this as an institution's production service.
- Live URL and access credentials are delivered privately; no secrets or raw research data are stored in this repository.
