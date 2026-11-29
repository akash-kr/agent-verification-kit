---
name: pull-request
description: Opens or updates a pull request whose description is generated from recorded evidence - the verdict, what was asked, what changed as a plain decision tree (if someone does X, Y happens), a before and after evidence table, screenshots, the recording, and how to undo it. Use when asked to "open a PR", "raise a pull request", "write the PR description", "attach the evidence" or "update the PR".
---

# Pull request

A reviewer should know in one screen what was asked, what the change does, and what proves it.
The description is generated, so two agents given the same evidence write the same one.

## Steps

1. Record the evidence first (`scripts/evidence start`, `run --before`, `attach`, `finish`). A
   change someone can see also needs pictures: follow the `evidence-media` skill.
2. Write `<evidence-dir>/changes.md`: the change as a decision tree (below).
3. Generate: `scripts/pr-body <evidence-dir> --not-checked "<what else you did not run>"`.
   It writes `pr-body.md` and `verification.html`, the same facts as a page.
4. Read `pr-body.md`. A result marked `Not checked` is either run now or left saying so.
5. Run the `gh pr create` command it prints. Its `--attach` flags upload the media.
   To update an open pull request, use the same flags with `gh pr edit <number>`.

## changes.md: what changed, as a decision tree

Plain bullets. A top line is what someone does or what happens; under it, what the product now
does. Add a third level only for a case inside a case.

```
- If you type 10 and press Apply
  - The total goes from $40 to $36 [2]
- If you type something that is not a number
  - It is refused
```

- The builder writes the lines, for the person using the product: no file, function or test names.
- Cover every item asked for, and the cases a careful reviewer would ask about (empty, wrong
  input, the thing that must stay the same). A case you did not handle still gets a line.
- `[2]` ties a result to evidence row 2. The checker adds the numbers, not the builder.
- Nobody types a result. The script reads the row and writes one of:

| Tag | The evidence row |
|---|---|
| Proven | failed on the old version, passes on the new |
| Same as before | passed on both |
| Works, old version not run | passes on the new version only |
| Shown | screenshots or a recording, no pass or fail |
| Fails | does not pass on the new version |
| Not checked | no row is tied to it |

The verdict is computed too: **Needs a fix** if any row fails, **Ready** if at least one result is
Proven. When nothing fails and nothing is Proven: **Unverified** (it can ship with that label), or
**Needs you** when the change touches a high-risk path from `agent-check.toml` (money, logins,
stored data).

## A change for search engines or link previews (SEO)

No screenshots are owed unless the visible page changed. Record three kinds of line:

| Line | How |
|---|---|
| What the change adds | `run --before --surface seo`: fetch the page from `$EVIDENCE_URL` as a crawler and expect the tag (title, description, canonical, preview card, structured data, sitemap entry). It fails on the old version, so it reads Proven. |
| What must stay the same | The same fetch for the pages and tags you did not mean to touch, and that no page says `noindex` or stops answering 200. It reads Same as before. |
| What only the live site can show | Rankings, clicks, how each app draws the card. Leave the tree line with no number, or use `--not-checked` with the date to look. Never a pass. |

## What you may write

| You write | Limit |
|---|---|
| The title | Under 70 characters. What changes for the person using it, not the file you edited. |
| `changes.md` | Each line under 15 words. Usually 2 to 6 top lines. |
| `--not-checked` | Only what has no line in the tree (a real payment provider, a large table). |

Never add to the generated file: headings, a summary or motivation section, a test plan, a
checklist, emoji, a sentence about how the work went, or a result you typed. Never edit a table
cell. If the table is wrong, the evidence is wrong: record it again.

## What the reader gets, in order

1. The verdict, one word or phrase.
2. **Asked:** the request, in the owner's words.
3. **What changed:** the tree, each result tagged.
4. **Evidence:** `# | Scenario | Before | After`, failures first, then `Screen | Before | After`
   and the recording, alone in its paragraph.
5. **Also not checked** and **Undo**.
6. Folded: the commands, and any rows past the first 12.

Nothing is said twice: the tree says how each result came out, so the table has no result column.

## How GitHub takes pictures and video

| Fact | Source |
|---|---|
| There is no API that uploads a file into a description. | Not mentioned in GitHub's REST or CLI docs |
| `gh --attach <file>` uploads an image or video and rewrites the local path in the body. Needs GitHub CLI 2.99.0 or newer and push access. Not on GitHub Enterprise Server. | docs.github.com, "Attaching files with GitHub CLI" |
| A video plays inline only when its `![](path)` is alone in a paragraph. In a sentence it becomes a link, so it cannot sit in a table cell. Video takes no alt text. | Same page |
| Images and GIFs up to 10 MB. Video up to 10 MB on a free plan, 100 MB on a paid one. PNG, JPEG, GIF, WebP, SVG, MP4, MOV, WebM. H.264 recommended. | docs.github.com, "Attaching files" |
| A description holds 65,536 characters. | GitHub's API error for a longer body |

`gh --version` older than 2.99.0, or no `gh` at all: once you have been asked to open the pull
request (see Stop), commit the media, push it, and pass
`--media-url https://raw.githubusercontent.com/<owner>/<repo>/<commit>/<evidence-dir>/media`.
Images then show inline in a public repository. A video is a link, so also make a GIF
(`scripts/media gif`) and name it like a screenshot so it lands in the screens table.

## Stop

Opening a pull request publishes it, and so does pushing media. Do either only when asked to, and
never to a repository you were not asked to change. First read `pr-body.md` and open every picture:
no secrets, real customer data, a person's details or a path from your machine, in the text, the
commands or a screenshot.
