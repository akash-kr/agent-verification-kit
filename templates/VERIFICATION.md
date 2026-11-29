# Verification rules for agents

Paste this into your AGENTS.md or CLAUDE.md. Each rule says what enforces it; the rest are rules
an agent follows because no check can see them.

## Done means observed

- "Done", "fixed" or "works" cites what you observed after the last edit: the command and its output,
  the page in a browser, the number against its source. Reading code is "inferred", never "verified".
- Verify by running the change: web in a browser, mobile in a simulator, a backend by running the
  service locally. Use the repo's verify skill (`.claude/skills/verify/`) before committing.
  Once `[gates] fresh` is on enforce, a push needs proof from that skill on this exact commit.
- Show evidence, not a green suite: `scripts/evidence start`, then one `scripts/evidence run --case
  "<what it proves>" --expect-... -- <the real request, call or command>` per case (a bug fix needs one
  with `--before`), then `scripts/evidence finish`. Never type a result. A case that can write on
  production waits for the owner's yes.
- Prefer the check you did not write: the old system on the same data, the real page, the real
  service's reply, a statement's own totals.

## Tests

- A bug fix shows the bug on the old code: record its case with `scripts/evidence run --before`.
- No tests for copy, layout, getters, constants or mocks: check those in the real output.
- Never switch a test off. A skip, a deleted test file or one moved out of the suite is refused at
  push once `[gates] guard` is on enforce, unless the owner grants that finding in `.guard-allow`.
- Never weaken an assertion to make a check pass. Shown: every removed or rewritten assertion is
  listed at push.

## When checks fail

- Three strikes: if the same check still fails after three fix attempts, stop and hand it to a
  human with the failing output and what you tried. Do not try a fourth idea on your own.
- Flaky tests: never skip one, add a sleep or rerun it until it passes. Find the cause. If you
  cannot, delete the test and record why in the commit message.
- A check that escalates says why, so the reviewer does not have to reconstruct it from the diff.

## The checks are not yours to change

- `.guard-allow`, `agent-check.toml`, `scripts/agent-check`, `scripts/guard`, git hooks and CI change only
  with the owner's approval of that exact change. CI reads the checker and its config from the base
  commit; the rest is protected only by CODEOWNERS with branch protection.
- New gates start in observe mode. Switch one to enforce only after its log shows no false positives.

## Learning from misses

- A miss becomes a rule only when it recurs (two or more changes) and can be seen in a diff. Write it
  as a `[[question]]` with the paths that trigger it, or as a test; the owner approves it.
- Every bug that ships becomes a review-eval case (`evals/review/`) with a one-sentence answer key,
  and a clean merged change of the same size becomes a control. Run `review-eval` after changing
  the reviewer's prompt or rules.
- Prune monthly: run `agent-check audit`, delete questions that never fire and
  approved diffs that no longer exist. Rules only grow unless someone removes them.
