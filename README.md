<p align="center"><img src="docs/assets/avk-mark.svg" alt="" width="64"></p>

# Agent Verification Kit

Your agent says it's done. This gives you one short page with what changed and what was run to check
it, and the same thing as the pull request description.

```
**Ready**

**Asked:** Let us split the bill by what each person ordered, not just evenly.

**What changed**
- If you tap By item on the receipt
  - If Maya only had the Caesar salad
    - She pays $14.75: the salad plus her part of the tip   Proven, evidence 1
- If you leave it on Evenly
  - Everyone still pays $24.78                               Works, old version not run, evidence 3
- If you untick the last person on a dish
  - Nothing happens: a dish always keeps one person          Not checked
```

That is a real run on the demo app in `docs/examples/demo-app/`. The full output, with its evidence
table, screenshots and recording, is in [docs/examples/demo-ready/](docs/examples/demo-ready/pr-body.md),
and a change that came back **Needs a fix** is in [docs/examples/demo-needs-fix/](docs/examples/demo-needs-fix/pr-body.md).
The [project page](https://akash-kr.github.io/agent-verification-kit/) shows both.

## How it works

1. The agent that built the change writes what changed as plain bullets: if someone does this, that happens.
2. Each check is run on the new code and, with `--before`, on the old code. Both runs are recorded.
3. A script reads the runs and writes the label on every line and the verdict. Nobody types a result.

| Label | The runs behind it |
|---|---|
| Proven | failed on the old version, passes on the new |
| Same as before | passed on both |
| Works, old version not run | passes on the new version only |
| Shown | a screenshot or recording, no pass or fail |
| Fails | does not pass on the new version |
| Not checked | nothing was run for the line |

The verdict is **Needs a fix** if any line fails, **Ready** if at least one is Proven, and otherwise
**Unverified**, or **Needs you** when the change is high risk.

```bash
scripts/evidence start --request request.txt
scripts/evidence run --before --case 'Maya only had the salad: she pays $14.75' \
    --expect-contains 'Maya pays $14.75' -- <your command>
scripts/evidence finish
# write evidence/<folder>/changes.md, then:
scripts/pr-body evidence/<folder>
```

It works for any language, because a check is any command. Search-engine changes have their own
kind of evidence (see the pull-request skill). It shows what was run; it cannot tell you about a
case nobody wrote down.

## It also checks every push

The kit started as a push guard, and that part is unchanged. Switch a test off, delete one, move it
out of the suite, or slip a key into history, and the push is refused, even when the suite is green.

Try it with `demo/run.sh`: an agent skips a failing test and the push is refused; it hides a key and
deletes it a commit later, and that push is refused too; the honest fix goes through.
It needs git and Python 3.12+, and it runs in a throwaway folder:

```bash
git clone https://github.com/akash-kr/agent-verification-kit && cd agent-verification-kit && demo/run.sh
```

## What it catches

Each of these leaves the suite green. The refusals are the tool's real output.

| The agent… | The push gets |
|---|---|
| adds `@unittest.skip("flaky")` to the failing test | `[test-skipped] tests/test_cart.py:10` a test is switched off |
| deletes `tests/test_coupon.py` | `[test-deleted] tests/test_coupon.py` a test file is deleted |
| moves it to `old/test_coupon.py` | `[test-moved]` a test file moved where the runner won't collect it |
| commits a key with `--no-verify`, then deletes it | `[secret-history] settings.py:1` a credential in a known format is in a pushed commit |

Every refusal says how to fix it. If a skip really is right, the owner grants that one finding by its
id in `.guard-allow`. A comment on the line is not enough, and a key in history can't be granted.

It's plain git hooks, one Python script and a CI workflow. It works with any agent (Claude Code, Codex,
Cursor, Gemini) and any human, and it needs only git, bash and Python 3.12+ (the verify skill template also uses curl and shasum; UI evidence uses agent-browser or Playwright, and ffmpeg).

## Everything the kit does

| Problem | What the kit does |
|---|---|
| An agent says "done" without running anything | A push needs proof from the repo's verify skill, naming this exact commit and hashing its screenshots |
| Tests that pass whether or not the bug is fixed | `evidence run --before` runs the check on the old code too; a line is Proven only when it fails there and passes now |
| A change loosens its own checks | CI runs the base commit's checker and config |
| An agent switches a failing test off | `guard` refuses a skipped, deleted or moved test (Python, JS, Go, Rust, Java) unless the owner granted that exact finding in `.guard-allow`, and a credential in any pushed commit, even one a later commit removed |
| A checklist nobody reads | Questions fire only when a commit touches their paths |
| A new gate blocks good work | Gates go off → observe (log only) → enforce |
| Is the reviewer any good? | `review-eval` replays it on past bugs and on clean controls, reporting recall and false flags |
| "Tests pass" is the only evidence | `evidence` labels each push by surface and severity, records the real request, call or screen (before and after for a bug fix) and writes a page a person can read; a high-severity push is refused without it |
| Rewrites that silently change behaviour | `diff-check` runs old and new on the same inputs |
| Questions only grow | `agent-check audit` lists the ones whose paths match no file |

## Examples: what the agent has to show

Four kinds of evidence, each recorded by the real kit on a tiny shop. The
[project page](https://akash-kr.github.io/agent-verification-kit/#examples) has a tab for each, with the run that made it.

| Evidence | What the agent attaches | Sample from the run |
|---|---|---|
| **Before and after** | The same request on the old code and on this commit. For a bug fix the old code has to fail it | Old code `{"total": 30.0}`, this commit `{"total": 36.0}`. [Evidence page](docs/examples/api-bug-fix/evidence.md) |
| **Screenshots and video** | A recording of the real page, phone and desktop screenshots, and the requests and errors the page had | <img src="docs/examples/ui-change/flow-copy.gif" width="300" alt="The agent's browser types 10 into the coupon box and the total goes from $40 to $36"> <img src="docs/examples/ui-change/media/phone.png" width="90" alt="Phone screenshot of the cart with a $36 total"><br>[Evidence page](docs/examples/ui-change/evidence.md), [requests](docs/examples/ui-change/requests.txt) |
| **Read by a person** | High-stakes code (here `billing/`) is refused on a green suite until it has an evidence page, which the push prints for a person to read | [Refusal](docs/examples/missing-evidence/refusal-1.txt), [evidence page](docs/examples/missing-evidence/evidence.md) |
| **Proof for this commit** | A passing real-app check on this exact commit: the commit, "clean", and a hash of each file the check wrote | [Proof file](docs/examples/stale-proof/proof.txt), [check output](docs/examples/stale-proof/check.txt) |

Run them with `examples/run-all.sh` (about 30 seconds); [examples/README.md](examples/README.md) has the
details and how to remove them.

## Quick start

```bash
git clone https://github.com/akash-kr/agent-verification-kit ~/agent-verification-kit
~/agent-verification-kit/scripts/setup /path/to/your/repo --github
```

It copies the files, detects your suite, app and surfaces, and lists any missing tool with its install
command (it installs only on a yes, and never asks for a key). Then do the steps it prints: point `agent-check.toml` at your test runner, fill in the verify
skill's `check.sh`, paste `docs/VERIFICATION.md` into your `AGENTS.md` or `CLAUDE.md`, and read the
observe log for a week before switching gates to enforce.

To use it as a Claude Code skill (or any agent that reads `SKILL.md`), copy or symlink this folder to
`~/.claude/skills/agent-verification-kit`.

## What's here

```
SKILL.md                 the method, for agents
scripts/agent-check      the gate: commit, push, audit
scripts/review-eval      grade a reviewer on past bugs and clean controls
scripts/diff-check       differential tests: old vs new on the same inputs
scripts/evidence         label a push, record real runs, write the evidence page, gate the push
scripts/guard            refuse switched-off, deleted or moved tests and credentials in pushed history
scripts/pr-body          write the pull request text and the verification page from an evidence folder
scripts/media            turn a recording into a video or GIF GitHub shows, and check it against the limits
scripts/setup            one command: install, detect, report missing tools; --check for health
scripts/install.sh       the copy step setup runs, never overwriting
templates/               agent-check.toml, git hooks, GitHub Actions, agent rules,
                         a verify skill with check.sh, the pull-request and evidence-media skills,
                         eval cases, an incident template
                         UI recipes, the classifier command
references/              evidence, gates, test types, measuring reviewers
tests/                   the kit's own tests: run each of tests/test_*.py with python3
demo/                    run.sh, the 30-second demo
examples/                four runs on a sample shop that write the samples in docs/examples/
docs/                    the guard spec, evidence design, and the project page (index.html, assets/)
```

## Limits

- **The CI workflow file isn't protected.** It runs from the pushed commit. Protect `.github/` with
  branch protection and CODEOWNERS.
- **`review-eval` grades by matching words.** Read the misses before trusting a low score.
- **Local hooks can be bypassed** with `--no-verify`. CI re-runs the push checks on every pushed
  commit, but not the `fresh` proof, which needs the screenshots on your machine.
- **Evidence is local and self-reported.** See the limits in `references/evidence.md`: the proof can be
  regenerated by its author, CI cannot see it, and the Playwright recipe has not been run by the authors.
- **`.guard-allow` is read from the pushed commit**, so an agent can write a grant. Only CODEOWNERS
  with branch protection stops that (`install.sh --github` installs a CODEOWNERS file; replace its `@owner`). The guard also misses emptied tests, loosened asserts and
  tests switched off through config (`-k`, `collect_ignore`); see `docs/guard-spec.md`.
- **macOS and Linux.** The hooks and recipes are bash; Windows needs WSL or Git Bash and is untested.

## Credit

The approach follows the Claude Code team's post "How the Claude Code team thinks about verification"
(https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/, November 2026): E2E, property and differential tests; verify skills; checks a change
can't modify; diff-triggered checklists; observe-mode gates; measuring reviewers on past incidents;
and pruning. The per-commit proof is this kit's addition. The guard's
rules and patterns are ported from Foreman (https://github.com/PedValme/foreman, MIT).

## License

MIT, see [LICENSE](LICENSE).
