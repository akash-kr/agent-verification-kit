---
name: evidence-media
description: Records the screenshots and short videos that prove a visible change, on the old version and the new, in a form GitHub shows inline. Use when a change can be seen (a page, an app screen, an email, a chart) and for "take a screenshot", "record a video", "show before and after", "make a GIF" or "attach a recording".
---

# Evidence media

A picture is evidence only when someone else can make the same one. So every file comes from a
command written down here, on a named version, at a fixed size.

## Picture, video, or neither

| The claim | Record |
|---|---|
| A value, a reply, a row, an exit code | Nothing. The text output is the evidence. |
| How one screen looks | Two screenshots: old and new, same size. |
| Something that takes steps or moves (a flow, a drag, an animation, a loading state) | One video of the new version, and a screenshot of the old one at the step where they differ. |
| A layout change | Screenshots at phone width (390 x 844) and desktop width (1280 x 800), old and new. |

## Rules

- One flow per video, 30 seconds at most. Start on the state before the first action and stop on
  the result.
- Same window size, same data, same starting state for old and new.
- A throwaway local copy only: no live site, no real keys, no real person's name, email or money on
  screen.
- Name the old version's screenshot `before-<name>.png` and the new one `<name>.png`. The pull
  request table pairs them by name.
- Nobody edits, crops or annotates a frame by hand.

## Record

**A web page.** Copy `.claude/skills/verify/ui/agent-browser.sh` (or `playwright.mjs`; in the kit itself they are under
`templates/ui-recipes/`), write the steps
of the flow where it says TODO, and run it against the new version. It leaves `flow.webm`,
`desktop.png`, `phone.png` and the page's errors and failed requests.

**The old version of the same page.**
```
git worktree add ../old <base-commit>       # the commit the change started from
# start ../old on another port, then:
agent-browser open http://127.0.0.1:<port>/
agent-browser set viewport 1280 800 && agent-browser screenshot media/before-desktop.png
agent-browser set viewport 390 844  && agent-browser screenshot media/before-phone.png
git worktree remove ../old
```

**An iPhone app in the simulator.**
```
xcrun simctl io booted screenshot media/home.png
xcrun simctl io booted recordVideo --codec h264 flow.mov      # Ctrl-C to stop
```

**An Android app in the emulator.**
```
adb exec-out screencap -p > media/home.png
adb shell screenrecord --time-limit 30 /sdcard/flow.mp4 && adb pull /sdcard/flow.mp4
```

**A terminal.** No video. Paste the command and its output as text.

## Make it fit GitHub

```
scripts/media mp4 flow.webm --out media/flow.mp4       # H.264, plays inline, under 10 MB
scripts/media gif flow.webm --out media/flow.gif       # plays without a click; use when a video can only be a link
scripts/media still media/flow.mp4 --out media/done.png --at last
scripts/media pair media/before-desktop.png media/desktop.png --out pair.png    # one image, old on the left
scripts/media check media/*                            # type, size and codec against GitHub's limits
```

Delete the `.webm` once the `.mp4` exists, then attach:
`scripts/evidence attach --case "<what this shows>" media/*.png media/*.mp4` (pictures and video
only: the recipe's console and network logs are text, and attach refuses them).

## Before you say it is recorded

Open every screenshot and the last frame of every video and read them. A blank page, a spinner, an
error banner or the wrong version is not evidence. Say which files you looked at.
