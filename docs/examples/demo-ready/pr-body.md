**Ready**

**Asked:** Let us split the bill by what each person ordered, not just evenly.

**What changed**
- If you tap By item on the receipt
  - Each dish shows who had it, and a tap unticks a person _Shown, evidence 6_
  - If Maya only had the Caesar salad
    - She pays $14.75: the salad plus her part of the tip _Proven, evidence 1_
  - If Theo and Priya share the tiramisu
    - Each is down for $4.00 of it _Proven, evidence 2_
  - With Theo off the salad and Maya off the spritz, the four shares still add up to $99.12 _Proven, evidence 4_
- If you leave it on Evenly
  - Everyone still pays $24.78 _Works, old version not run, evidence 3_
- If you untick the last person on a dish
  - Nothing happens: a dish always keeps one person _Not checked_

**Evidence**

| # | Scenario | Before | After |
|---|---|---|---|
| 1 | Maya only had the Caesar salad: she pays for it plus her part of the tip | exit 1, expected 0; output lacks 'Maya pays $14.75' | output has `Maya pays $14.75` |
| 2 | Theo and Priya share the tiramisu: each is down for half | exit 1, expected 0; output lacks 'Tiramisu: $4.00 each' | output has `Tiramisu: $4.00 each` |
| 3 | Left on Evenly, everyone still pays $24.78 | not run | output has `Each pays $24.78` |
| 4 | Every share still adds up to the bill, $99.12 | exit 1, expected 0; output lacks 'Shares add up to $99.12' | output has `Shares add up to $99.12` |
| 5 | The bill screen before and after, phone and desktop | see below | see below |
| 6 | Recording: switch to By item and untick Maya on everything but the salad | see below | see below |

| Screen | Before | After |
|---|---|---|
| desktop | ![desktop, before](media/before-desktop.png) | ![desktop, after](media/desktop.png) |
| phone | ![phone, before](media/before-phone.png) | ![phone, after](media/phone.png) |

[Recording: flow.mp4](media/flow.mp4)

**Also not checked:** a real phone (phone width was checked in a desktop browser)

**Undo:** `git revert f8279dd536`

<details><summary>Commands run (4)</summary>

```
# 1. Maya only had the Caesar salad: she pays for it plus her part of the tip
agent-browser open "$EVIDENCE_URL/" >/dev/null && agent-browser click "[data-mode=item]" >/dev/null && for d in pizza fries lasagna spritz tiramisu; do agent-browser click "[data-item=$d] [data-person=maya]" >/dev/null || exit 1; done && for p in theo priya sam; do agent-browser click "[data-item=salad] [data-person=$p]" >/dev/null || exit 1; done && echo "Maya pays $(agent-browser get text "[data-person=maya] .amt")"

# 2. Theo and Priya share the tiramisu: each is down for half
agent-browser open "$EVIDENCE_URL/" >/dev/null && agent-browser click "[data-mode=item]" >/dev/null && agent-browser click "[data-item=tiramisu] [data-person=maya]" >/dev/null && agent-browser click "[data-item=tiramisu] [data-person=sam]" >/dev/null && echo "Tiramisu: $(agent-browser get text "[data-item=tiramisu] .per")"

# 3. Left on Evenly, everyone still pays $24.78
agent-browser open "$EVIDENCE_URL/" >/dev/null && echo "Each pays $(agent-browser get text "#each")"

# 4. Every share still adds up to the bill, $99.12
agent-browser open "$EVIDENCE_URL/" >/dev/null && agent-browser click "[data-mode=item]" >/dev/null && agent-browser click "[data-item=salad] [data-person=theo]" >/dev/null && agent-browser click "[data-item=spritz] [data-person=maya]" >/dev/null && echo "Shares add up to $(agent-browser eval "(\"\$\" + ([...document.querySelectorAll(\".person .amt\")].reduce((a, e) => a + Math.round(parseFloat(e.textContent.slice(1)) * 100), 0) / 100).toFixed(2))" | tr -d "\"")"
```

</details>
