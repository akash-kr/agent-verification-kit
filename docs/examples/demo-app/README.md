# Halves: a small bill splitter for the demo examples
Run `python3 server.py` here and open http://127.0.0.1:8000/ (set `PORT` for another port). No dependencies, no network, made-up data.
`old.html` is the base version: split a dinner bill evenly with a tip.
`index.html` is the final version: Split by item (recorded in `../demo-ready`), then Round up (recorded in `../demo-needs-fix`).
Round up still has the flaw that example caught: at a 20% tip it rounds $25.20 down to $25.00, so the bill is $0.80 short.
