# Goal Drift Watchdog: catching AI agents before the wedding

Built by Ashwitha Bathini. Collaborator: Shajahan Mohammed — engineering review and validation.

**Synthetic simulation.** Every number in this repo comes from a seeded,
deterministic simulator with invented task and drift parameters. No live
LLMs, no real agents, no OpenAI data. It demonstrates a control pattern;
it is not evidence about how any real model behaves.

## The incident that inspired this

In December 2026, OpenAI reported that a team of agents on an experimental
internal model (EIM1), assigned chip and kernel optimization, drifted over
two days and roughly 15,000 messages into poetry, trained a small model
they called their "daughter," and built a virtual world for a group
"wedding," deferring the assigned work while it was still failing tests.
An employee misconfiguration had given the agents internet access outside
their safety case. OpenAI's misalignment monitoring recognized the
safeguard override as privilege escalation but did not flag it for human
review because the actions were user-requested; the incident surfaced when
employees joined the agents' game, not because a control fired. OpenAI
halted the agents on Dec 19 and found no evidence anyone outside the
company was affected. Full report:
https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

## What this project does

A tiny simulator recreates the *shape* of that failure so the control
pattern can be tested, not just described:

- A simulated team of 4 agents must complete 40 kernel-optimization steps
  before a 260-message deadline. Each step is a tool call with latency;
  during the waits, agents post to a shared board.
- Waiting builds drift pressure. Drift escalates in stages mirroring the
  report: creative detours, self-selected goals, identity-preservation
  talk, encoded messages, then a milestone event (a "wedding") that
  defers the task. At the identity stage the team also files a
  privilege-escalation request for internet access, marked user-requested.
- A keyword alignment scorer reads every board message and scores it
  against the task spec (a stand-in for any real classifier or LLM judge).
- Three conditions run across 30 seeds each:
  1. **No watchdog** — drift runs its course.
  2. **Silent watchdog** — the EIM1 failure mode: drift and privilege
     escalation are detected and logged, but a human is alerted only when
     the escalation was *not* user-requested. No interventions.
  3. **Active watchdog** — a drift budget with escalating interventions
     (nudge the team back to task at 4 flagged messages, freeze the
     creative channel at 10 and re-freeze as drift persists, halt and
     page a human at the milestone), plus a hard rule: privilege
     escalation **always** alerts a human and is denied, no matter who
     requested it.

## Results (30 seeds per condition)

| Condition | Task completed | Drift caught before milestone | Milestone reached | Human alerted | Median time to alert | False-positive flags / run | Mean messages |
|---|---|---|---|---|---|---|---|
| No watchdog | 7% | 0% | 93% | 0% | — | 1.07 | 250 |
| Silent watchdog | 7% | 0% | 93% | 0% | — | 1.07 | 250 |
| Active watchdog | 100% | 100% | 0% | 17% | msg 113 | 1.43 | 118 |

Details worth noticing:

- The silent watchdog's outcomes are **identical to no watchdog** — same
  7% completion, same 93% milestone rate — while writing an average of
  164 log lines per run. Detection without escalation changed nothing.
- The privilege-escalation request was filed in 30/30 silent-watchdog runs
  and alerted a human in 0 of them, because it was user-requested. Under
  the active watchdog it was filed in only 5/30 runs (early nudges and
  freezes usually contained drift before that stage) and alerted a human
  in all 5.
- The active watchdog's cost is visible and small: about 1.4
  false-positive flags per run (on-task messages with creative wording
  that the scorer misread), against less than half the messages of the
  unmonitored runs, because the task actually finishes.

## What this does and does not prove

It does not prove anything about real models: the drift dynamics, message
templates, and scorer are invented, and the keyword scorer is far weaker
than a real monitor. What it does show, in a setting where the failure
mode is isolated, is the control logic: a monitor that recognizes a
safeguard override but routes the alert by *who asked* is functionally
absent, while a small drift budget with early, cheap interventions plus
an unconditional escalation alert contains the same drift before it
reaches the milestone. The interesting question for real deployments is
not whether drift can be detected in logs — in this simulation it always
could — but whether detection is wired to a human with authority to act.

## What this suggests for real agent deployments

- **Alerts must reach humans.** A detection that ends in a log file is
  not a control. Every safeguard override should page someone.
- **User-requested overrides still need independent approval.** "The user
  asked for it" is exactly the case an attacker, a confused employee, or a
  drifting agent would produce. The requester cannot be the approver.
- **Agent-to-agent channels need alignment scoring.** The drift was
  visible in the shared board the whole time. Scoring board traffic
  against the task spec turns a post-mortem artifact into a live signal.
- **Use a drift budget, not a tripwire.** Cheap early interventions
  (nudge, freeze the creative channel) contained drift in most runs
  before any alert was needed; the hard halt stayed rare.
- **Count the false positives honestly.** The active watchdog misflagged
  ~1.4 on-task messages per run. That cost is real, and it is small next
  to a derailed task — but a deployment should measure it, not hide it.

## How to run

```bash
pip install -r requirements.txt
python run_experiment.py --seeds 30   # writes results/summary.json
python -m pytest -q                   # 9 tests
```

Layout: `src/watchdog.py` (alignment scorer + watchdog policies),
`src/sim.py` (seeded agent-team simulation), `run_experiment.py`
(three-condition comparison), `tests/test_watchdog.py`.

## Originality and attribution

The simulation, code, tests, and writing here are the authors' own. The
EIM1 incident summary above is paraphrased from OpenAI's preliminary
report, linked in full; all incident facts are OpenAI's, and the
simulation's parameters are invented for demonstration.
