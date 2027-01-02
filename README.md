# Car Care Hub Twin

## ▶ Play it live (no download needed)

**[Open the Car Care Hub Twin in your browser](https://abhiscience.github.io/car-care-hub-twin/Car_Care_Hub_Twin.html)**

Click, move the sliders and watch the site's transactions and revenue change.


An interactive digital twin of an illustrative ADNOC-style fuel station with car care attached. It shows the 10% transaction test from my deck at site level: the Oasis store brings the transactions, car care brings the revenue.

Independent outside-in view by Abhinav Sharma (candidate), built only on public information to Q3/9M 2026. Not ADNOC Distribution material. The site is illustrative, not a real station.

## How to open

Double-click `Car_Care_Hub_Twin.html`. It opens in any modern browser (Chrome, Edge, Safari) and needs no install. An internet connection loads the deck fonts; without one it falls back to system fonts and works the same.

## How to use it (about 2 minutes)

1. Read the strip at the top: today vs the plan at month 24 in four numbers.
2. Press **Play the plan**. The site starts at today, then switches on one lever at a time, with a caption for each step:
   - store conversion (L1)
   - wash levers (L3b, L3c)
   - lube levers (L4a, L4c)
   - add-on sales
3. Move the sliders under **Run your own case**. Results, station loads and "What this run says" update live. A station turns red when it cannot keep up.
4. Each car's badge shows what it came for: store, lube, wash, inspection, or tyre or battery. Faded cars are fuel and store only.
5. Scroll down for:
   - the network waterfall from the deck
   - the vehicle parc: brand mix, markets and UAE trade areas
   - the car-care levers with owners
   - every input, tagged PUBLIC, DERIVED or ASSUMPTION

## Files

| File | What it is |
|---|---|
| `Car_Care_Hub_Twin.html` | The twin: one self-contained page |
| `model/hub_twin_model.py` | Python model behind every default number (Monte Carlo, queueing check, forecourt sizing) |
| `model/twin_data.json` | The model's output, embedded in the page |
| `model/ext/ccdata.json` | Inputs from my GCC touchpoint model (levers, parc pockets, Monte Carlo) |

To re-run the model: `cd model && python3 hub_twin_model.py` (needs Python 3 and numpy). It rewrites `twin_data.json`.

## Key figures (today → plan, busy hour)

| Measure | Today | Plan at month 24 |
|---|---|---|
| Non-fuel transactions an hour | 60.2 | 69.7 (+16%) |
| Non-fuel revenue an hour, AED | 2,500 | 3,158 (+26%) |
| Car care share of revenue | 68% | 73% |
| Tunnel wash load | 55% | 70% (next constraint) |

Re-check all figures against ADNOC Distribution's FY 2026 results (due about 10 Feb 2027) before use.
