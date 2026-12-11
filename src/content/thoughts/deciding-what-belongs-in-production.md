---
title: "Deciding What Belongs in Production"
date: 2026-12-12
description: "When an agent can build a change, ship it dark and watch it ramp, most of my work becomes deciding what to ship and writing down what success looks like."
---

For most of my career, the expensive part of a feature was building it. Planning, estimation and code review all existed to protect that cost. If a change was going to take two engineers three weeks, you wanted to be fairly sure it was the right change before anyone started typing.

That assumption no longer holds for a large share of the work I see. An agent can take a well-described change, write it, write the tests, open the PR and address review comments in about the time it used to take me to write the ticket. Once building costs that little, a lot of the process designed to protect it starts to look like overhead. "Should we build this?" still matters, but most of my time now goes into a different question: how will we know if it worked?

## The loop I run today

I describe the change and, more importantly, what success looks like. The agent builds it behind a feature flag that defaults to off, and the code ships to production in that dormant state. That step is low-risk rather than free, since new dependencies and initialisation paths are live and the flag check itself has to fail closed. Then the flag turns on for internal accounts or a 1% cohort, and the rollout is measured against the telemetry I asked for: error rates on the affected paths, latency, the business metric the change was supposed to move, and a guardrail that would tell us we broke something next door. If the numbers hold, the rollout widens in steps. If a guardrail trips, the flag goes off automatically and the agent writes up what it saw.

Say the change replaces a fixed five-second retry on outbound webhooks with exponential backoff and jitter. The criteria I'd hand over look something like this:

- Delivery success rate for the cohort is at least two points above control after 48 hours.
- p95 time to successful delivery stays under ten minutes, since backoff trades speed for success.
- Outbound requests per delivered message stay within 20% of control, so the new policy isn't just hitting customer endpoints harder.
- Duplicate deliveries caught by the idempotency check do not increase.
- Roll back automatically if the delivery workers' own error rate passes 0.5% or the global queue-depth alert fires.

That list is most of my contribution. The agent will write a cleaner backoff function than I would at four on a Thursday afternoon. It has no way of knowing, unless I tell it, that our customers care more about duplicates than latency, or that the queue alert is the one that pages someone at night.

## Progressive delivery used to be a luxury

None of the mechanics are new. Companies with strong platform teams have shipped dark and ramped by percentage for over a decade. What changed is the cost of doing it for every change. Wiring a flag, adding the right metrics, configuring the analysis and reading the results of a two-day ramp was real work, so most teams saved it for launches they were nervous about. Everything else went out with a deploy and a hopeful look at Grafana.

The watching itself doesn't need a language model. Argo Rollouts, Flagger and most flag platforms can compare a cohort with control and roll back on a threshold deterministically, and that is where the rollback trigger belongs. What used to need a person was everything around it: choosing the metrics for this particular change, writing the analysis config, reading results that are ambiguous rather than clearly bad, deciding whether to widen, and explaining what happened afterwards. The agent now does that work at close to zero cost. So the discipline we used to reserve for big launches becomes the default for small ones. I think that is the biggest practical gain, because small changes were always where the unexamined risk lived. Nobody writes a rollout plan for a retry tweak, yet a badly tuned retry is one of the more dependable ways to turn a small outage into a large one.

I let the agent make the ramp decisions inside the bounds I've written. Whether it also takes the last step to 100% depends on blast radius. For an internal tool or a cosmetic change, it can. For anything on the request path of a paying customer, I usually read the summary first.

## What I still own

Most of my week now goes into writing criteria and reading rollout summaries, and less of it into reading diffs. That has made me feel more responsible for what ships, oddly. When a change goes wrong, the cause is usually upstream of the code: I asked for the wrong thing, or I told the agent to watch the wrong number.

Deciding what should exist in production at all is still a human call, and cheap code makes it harder. When shipping is nearly free, it's tempting to ship everything and let the metrics sort it out. That fills the product with half-features and the codebase with flags nobody remembers adding. Someone has to say no, and has to be able to say what a change is for in a sentence a customer would recognize.

"Conversion goes up" can be satisfied by a change that makes the cancel button harder to find, and the agent will optimize for exactly what you wrote. Good criteria pair the metric you want to move with the ones that would show you moved it the wrong way. They also have to respect the traffic you actually have. A 1% cohort over two days often can't detect a two-point difference, so the ramp schedule should follow from how much data a real answer needs. Plenty of changes, like refactors and internal cleanups, won't move any business metric at all. For those the criteria are only the guardrails, and the bar is that nothing gets worse.

Before a wide rollout I still spend about ten minutes verifying things myself. I use the feature the way a customer would, read the agent's summary, and open two or three raw traces instead of trusting the aggregates. Dashboards average away the odd cases, and clicking through the thing once has caught more problems for me than any p95 chart.

## What the loop can't catch

Some changes can't be undone by flipping a flag. Schema migrations, data backfills, billing logic, permission changes and anything that emails a customer all leave effects behind. Turning the flag off doesn't unsend the email or refund the charge. Even the webhook example has a version of this, because messages already scheduled under the new backoff keep that schedule after the flag goes off. For the truly irreversible cases I want a person reading the diff and a written plan before anything runs. The agent can draft that plan, but someone accountable has to sign off on it.

Telemetry also misses whole classes of bugs. An authorization check that's too permissive, personal data written to a log, or a calculation that is quietly wrong will all look healthy on a dashboard. Reading fewer diffs doesn't mean reading none. Anything that touches auth, data handling or money still gets a human review of the code, and I want the agent to route those diffs to me rather than judge them safe on its own.

Low-traffic features are another gap. If forty customers use something, a 1% cohort tells you nothing. Ramping still limits the blast radius, but "the metrics look fine" carries much less weight and manual testing has to do more of the work.

Then there is flag debt. Every flag is a branch in production that someone will have to reason about later, and an agent can add one in seconds. The simplest discipline I know is to give every flag an expiry date when it's created, written next to its success criteria. Whatever ramps a flag to 100% should also open the PR that deletes it, along with the code path it replaced.
