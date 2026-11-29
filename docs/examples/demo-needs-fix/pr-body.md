**Needs a fix**

**Asked:** Add a Round up switch so everyone pays a whole-dollar amount, with the extra going to the tip.

**What changed**
- If you turn on Round up
  - At an 18% tip, everyone pays $25.00 instead of $24.78 _Proven, evidence 1_
  - The extra $0.88 is added to the tip _Proven, evidence 2_
  - At a 20% tip, everyone pays $26.00, so the bill is covered _Fails, evidence 3_
- If you leave Round up off
  - Everyone still pays $24.78 _Works, old version not run, evidence 4_

**Evidence**

| # | Scenario | Before | After |
|---|---|---|---|
| 3 | Round up on, 20% tip: each $25.20 share should become $26.00 so the $100.80 bill is covered | exit 1, expected 0; output lacks 'Each pays $26.00' | output lacks 'Each pays $26.00'; got `Each pays $25.00` |
| 1 | Round up on, 18% tip: each $24.78 share becomes $25.00 | exit 1, expected 0; output lacks 'Each pays $25.00' | output has `Each pays $25.00` |
| 2 | Round up on, 18% tip: the extra $0.88 is added to the $15.12 tip | exit 1, expected 0; output lacks 'Tip $16.00' | output has `Tip $16.00` |
| 4 | Round up off: everyone still pays $24.78 | not run | output has `Each pays $24.78` |
| 5 | 20% tip, before and after turning Round up on, phone and desktop | see below | see below |

| Screen | Before | After |
|---|---|---|
| desktop | ![desktop, before](media/before-desktop.png) | ![desktop, after](media/desktop.png) |
| phone | ![phone, before](media/before-phone.png) | ![phone, after](media/phone.png) |

**Also not checked:** a real phone (phone width was checked in a desktop browser)

**Undo:** `git revert d4240f8b54`

<details><summary>Commands run (4)</summary>

```
# 1. Round up on, 18% tip: each $24.78 share becomes $25.00
agent-browser open "$EVIDENCE_URL/" >/dev/null && agent-browser click "#roundup" >/dev/null && echo "Each pays $(agent-browser get text "#each")"

# 2. Round up on, 18% tip: the extra $0.88 is added to the $15.12 tip
agent-browser open "$EVIDENCE_URL/" >/dev/null && agent-browser click "#roundup" >/dev/null && echo "Tip $(agent-browser get text "#tip-amt")"

# 3. Round up on, 20% tip: each $25.20 share should become $26.00 so the $100.80 bill is covered
agent-browser open "$EVIDENCE_URL/" >/dev/null && agent-browser click "[data-tip=\"20\"]" >/dev/null && agent-browser click "#roundup" >/dev/null && echo "Tip $(agent-browser get text "#tip-amt"), round-up $(agent-browser get text "#round-amt")" && echo "Each pays $(agent-browser get text "#each")"

# 4. Round up off: everyone still pays $24.78
agent-browser open "$EVIDENCE_URL/" >/dev/null && echo "Each pays $(agent-browser get text "#each")"
```

</details>
