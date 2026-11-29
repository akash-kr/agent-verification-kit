# Gates, modes and keeping checks out of reach

## Modes

```toml
[gates]
fresh = "observe"      # real-app proof for this exact commit
guard = "observe"      # no test switched off, deleted or moved out of tests/ (scripts/guard)
evidence = "observe"   # a push whose severity owes evidence has a passing evidence folder
```

- **off** skips the gate.
- **observe** prints `agent-check observe mode, would refuse (not blocking)` and appends a line to
  `.git/agent-check-observe.log`.
- **enforce** refuses.

These always enforce, whatever the config: a credential in the diff or in any pushed commit (guard's
`secret-history`, which no grant passes), an untracked file beside a staged
one, a push behind upstream, uncommitted files at push, and a failing suite.

Roll out a gate in this order: observe for a week, read the log, fix each false positive (in the check,
not with an exception), then enforce. A gate that blocks good work trains people to bypass it.

The `fresh` proof and the `evidence` gate run only locally: CI has neither the screenshots nor the evidence folder.

## Changes cannot edit their own checks

| Layer | What protects it |
|---|---|
| The checker and its config, in CI | `git show $BASE:scripts/agent-check` and `--config-from $BASE`: the base commit judges the PR |
| The CI workflow file | **not covered by the checker**: the workflow runs from the pushed commit. Use branch protection with the CODEOWNERS file `install.sh --github` adds, and read every change to it |
| Guard grants (`.guard-allow`) | read from the pushed commit, so held like the workflow file: CODEOWNERS and branch protection. A grant names one finding id, which changes with the line, the test under it or the file |
| Evidence (`evidence` gate) | severity is recomputed from paths and the base's config, and the proof hashes the page; local only, see `references/evidence.md` |
| Local hooks | run from the working tree; a local user can always bypass them. CI is the gate that counts |

A PR that legitimately changes the checker is judged by the old checker. That's the point: the new
version applies from the next PR.

## Questions triggered by the diff

```toml
[[question]]
paths = ["billing/", "webhooks/"]
ask = "Can a retry, restart or duplicate webhook charge or grant twice? (incident 2026-03-02)"
```

Printed by `agent-check commit` only when a staged path matches, so the 3 to 10 that apply get read
instead of a list of 40 getting skimmed. Each question should name the incident it came from. Delete
one that never fires: `audit` names a question whose paths match no tracked file, and
`git log -- <paths>` shows how often its paths change.
