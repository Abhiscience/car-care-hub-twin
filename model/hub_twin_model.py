"""
Car care hub digital twin - inputs for the isometric site simulation.
Extends adnoc_carcare_model.py v3 + nfr_growth_city.py. Public figures tagged; assumptions ranged.
Writes twin_data.json.
"""
import json, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import numpy as np

rng = np.random.default_rng(3)
N = 20000
SEG = ["Toyota", "Nissan", "Mitsubishi", "Chinese brands", "Other brands"]

# ---------- PUBLIC: brand shares of new-car sales, %
mix_2025 = np.array([24.4, 14.1, 6.2, 17.5, 0])   # bestsellingcarsblog FY2025 (Toyota, Nissan); ZigWheels (Mitsubishi 6.2);
mix_2025[4] = 100 - mix_2025[:4].sum()            # Chinese 17.5% = model v3 estimate (Jetour 5.1 + others)
jetour_26, byd_26 = 8.0, 4.6                       # ZigWheels 18 Nov 2026: Jetour 8.0, Jetour+BYD 12.6
other_cn = (12.4, 10.0, 15.0)                      # ASSUMPTION: other Chinese brands held at 2025 level (17.5-5.1)
mix_9m26 = np.array([20.9, 12.9, 10.6, jetour_26 + byd_26 + other_cn[0], 0])
mix_9m26[4] = 100 - mix_9m26[:4].sum()
sales_2025, sales_9m26 = 335_772, 188_949          # PUBLIC: BSCB FY25; ZigWheels 9M26 (-21.6%)
CC = json.load(open("ext/ccdata.json"))            # user's GCC touchpoint model (folder: ADNOC NFR GROWTH FORECAST)
FACT = {f["metric"]: f for f in CC["facts"]}
parc0 = FACT["uae_parc"]["value"] * 1e6            # PUBLIC: Salik active registered vehicles, Q3 2025 (4.65 m)

# ---------- ASSUMPTIONS
A = dict(
    parc_mix_eq_sales=True,          # parc today ≈ 2025 sales mix (verify: car-park brand count at 5 stations)
    sales_2026=(sales_9m26 / 0.75, 240_000, 270_000),
    sales_2027=(270_000, 240_000, 310_000),
    scrap=(0.04, 0.03, 0.05),        # share of parc retired a year
    lube_prop=dict(Toyota=1.0, Nissan=1.0, Mitsubishi=1.0, Chinese=(0.6, 0.4, 0.8), Other=0.9),
)

def parc_mix(cn):
    """ASSUMPTION: installed parc skews older -> more Toyota/Nissan, fewer Chinese (recent entrants).
    Base Toyota 28, Nissan 20 (Nissan held 16.5% of 2024 sales, PUBLIC BSCB), Mitsubishi 6, Chinese 8 (5-12).
    Verify publicly: count badges in 5 station forecourts / mall car parks (n>=500)."""
    m = np.array([28.0, 20.0, 6.0, cn, 0]); m[4] = 100 - m[:4].sum(); return m

def project(s26, s27, scrap, ocn, cnp=8.0):
    m26 = mix_9m26.copy(); m26[3] = jetour_26 + byd_26 + ocn; m26[4] = 100 - m26[:4].sum()
    parc = parc0 * parc_mix(cnp) / 100
    parc = parc * (1 - scrap) ** 2.5
    parc = parc + sales_2025 / 2 * mix_2025 / 100 + (s26 + s27) * m26 / 100
    return parc / parc.sum() * 100, parc.sum()

base_2028, parc_2028 = project(A["sales_2026"][0], A["sales_2027"][0], A["scrap"][0], other_cn[0])

def lube_index(mix, cn):
    p = np.array([1.0, 1.0, 1.0, cn, 0.9])
    return float((mix / 100 * p).sum())

mix_parc = parc_mix(8.0)
idx = {k: lube_index(m, 0.6) for k, m in [("parc", mix_parc), ("new", mix_9m26), ("p2028", base_2028)]}

# Monte Carlo on the 2028 lube-demand change
t = lambda lo, b, hi: rng.triangular(lo, b, hi, N)
d = []
s26, s27, sc, cn, oc, cp = t(240e3, sales_9m26/0.75, 270e3), t(240e3, 270e3, 310e3), t(.03, .04, .05), t(.4, .6, .8), t(10, 12.4, 15), t(5, 8, 12)
cn28 = []
for k in range(N):
    m, _ = project(s26[k], s27[k], sc[k], oc[k], cp[k])
    cn28.append(m[3])
    d.append(lube_index(m, cn[k]) / lube_index(parc_mix(cp[k]), cn[k]) - 1)
cn28 = np.array(cn28)
d = np.array(d)

# ---------- HUB FLOWS (illustrative hub, like ADNOC's "The Hub" format; 8 operational per Q3 MD&A)
# Network split of car-care visits [DERIVED from model v3]: wash 6.03 m, lube 0.97 m, VIC 1.40 m
net = dict(wash=6.03, lube=0.97, vic=1.40)
tot = sum(net.values())
share = {k: v / tot for k, v in net.items()}
# Plan uplift by activity at M24 [nfr_growth_city.py base]: lube visits +262k, wash +693k, VIC unchanged
LV = {l["lever"].split()[0]: l for l in CC["levers"]}
wash_add = sum(LV[k]["base_m"] for k in ("L3a", "L3b", "L3c"))   # tunnels, auto-wash upgrade, subscription
lube_add = sum(LV[k]["base_m"] for k in ("L4a", "L4b", "L4c"))   # bay utilisation, retrofit, OEM & fleet
lube_add_site = LV["L4a"]["base_m"] + LV["L4c"]["base_m"]       # L4b adds new sites, not hub volume
uplift = dict(lube=lube_add_site / net["lube"], wash=wash_add / net["wash"], vic=0.0)
cc_levers = [dict(id=k, name=LV[k]["lever"][len(k)+1:], txn_m=LV[k]["base_m"], exp_m=LV[k]["expected_m"],
                  aed=LV[k]["aed_rev_base_m"], aed_lo=LV[k]["aed_rev_low_m"], aed_hi=LV[k]["aed_rev_high_m"],
                  owner=LV[k]["owner"], kpi=LV[k]["kpi"], target=LV[k]["target_2027"], risk=LV[k]["risk"])
             for k in ("L3a", "L3b", "L3c", "L4a", "L4b", "L4c")]
H = dict(
    arrivals_per_h=30,            # ASSUMPTION 20-40: hub car-care arrivals in a busy hour (verify: count at a Hub, 1 h)
    lube_bays=4, tyre_bays=2, vic_lanes=3,
    lube_min=dict(today=30, plan=25),     # ASSUMPTION; plan = FRT standard + pre-staged filters
    tyre_min=25, vic_min=15, wash_gap_min=1.5, wash_min=6, checkin_min=dict(today=1.2, plan=0.5), checkin_lanes=2,
    attach=dict(today=0.10, plan=0.30),   # ASSUMPTION today 5-15%; plan = model lever (+20 pp)
    lube_then_wash=dict(today=0.15, plan=0.25),
    walkin_tyre=0.03,
)
sc_rates = {}
for sc_ in ("today", "plan"):
    up = {k: (1 + uplift[k]) if sc_ == "plan" else 1 for k in share}
    lam = {k: H["arrivals_per_h"] * share[k] * up[k] for k in share}
    lube_util = lam["lube"] * H["lube_min"][sc_] / (60 * H["lube_bays"])
    tyre_lam = lam["lube"] * H["attach"][sc_] + H["arrivals_per_h"] * H["walkin_tyre"]
    sc_rates[sc_] = dict(
        lam={k: round(v, 2) for k, v in lam.items()}, total=round(sum(lam.values()), 1),
        lube_util=round(lube_util, 3),
        tyre_util=round(tyre_lam * H["tyre_min"] / (60 * H["tyre_bays"]), 3),
        vic_util=round(lam["vic"] * H["vic_min"] / (60 * H["vic_lanes"]), 3),
        wash_util=round((lam["wash"] + lam["lube"] * H["lube_then_wash"][sc_]) * H["wash_gap_min"] / 60, 3),
    )

out = dict(
    seg=SEG,
    mix=dict(parc=[round(x, 1) for x in mix_parc], sales25=[round(x, 1) for x in mix_2025], new=[round(x, 1) for x in mix_9m26], p2028=[round(x, 1) for x in base_2028]),
    parc_2028_m=round(parc_2028 / 1e6, 2),
    lube_idx=idx, lube_chg_2028=dict(base=round(idx["p2028"] / idx["parc"] - 1, 4),
                                     p10=round(float(np.percentile(d, 10)), 4), p90=round(float(np.percentile(d, 90)), 4)),
    cn_2028=dict(p10=round(float(np.percentile(cn28, 10)), 1), p90=round(float(np.percentile(cn28, 90)), 1)),
    lube_prop=[1.0, 1.0, 1.0, 0.6, 0.9],
    share={k: round(v, 3) for k, v in share.items()}, uplift={k: round(v, 3) for k, v in uplift.items()},
    hub=H, rates=sc_rates, cc_levers=cc_levers, wash_add=round(wash_add, 2), lube_add=round(lube_add, 2),
    facts={k: dict(v=FACT[k]["value"], src=FACT[k]["source"]) for k in ("uae_parc", "ksa_parc", "egypt_parc", "uae_car_wash_sites",
           "uae_lube_sites", "uae_tunnels", "uae_vic", "nfr_txn_9m26", "nfr_txn_9m26_yoy", "nfr_txn_fy25_yoy", "stations_uae")},
    anchors=CC["anchors"], mc=CC["mc_summary"],
    pockets=sorted([dict(p=x["pocket"], c=x["country"], parc=x["parc_k"], g=x["parc_growth_pct"], sites=x["adnoc_carcare_sites"],
                         vps=x["veh_per_adnoc_carcare_k"], comp=x["competitor_carcare"], score=x["white_space_score"], pr=x["priority"],
                         add=x["add_total_24m"]) for x in CC["pockets"] if x["country"] == "UAE"], key=lambda r: -r["parc"]),
    countries=[dict(c=c, parc=round(sum(x["parc_k"] for x in CC["pockets"] if x["country"] == c) / 1e3, 2),
                    sites=sum(x["adnoc_carcare_sites"] or 0 for x in CC["pockets"] if x["country"] == c),
                    comp=sum(x["competitor_carcare"] or 0 for x in CC["pockets"] if x["country"] == c)) for c in ("UAE", "KSA", "Egypt", "Other GCC")],
)
json.dump(out, open("twin_data.json", "w"), indent=1)
print("parc today", mix_parc.round(1), "CN 2028 range", out["cn_2028"]); print("mix 2025", mix_2025.round(1)); print("mix 9M26", mix_9m26.round(1)); print("mix 2028", base_2028.round(1), round(parc_2028/1e6, 2), "m")
print("lube idx", {k: round(v, 3) for k, v in idx.items()}, "chg 2028", out["lube_chg_2028"])
print("visit share", out["share"], "uplift", out["uplift"])
for k, v in sc_rates.items(): print(k, v)

# ================= v2: hub economics, queueing check, link to the 10% test (deck)
from math import factorial
def erlang_c_wait(lam_h, svc_min, c):
    """Mean wait (min) in an M/M/c queue; inf if over capacity."""
    a = lam_h * svc_min / 60.0
    if a >= c: return float("inf")
    s = sum(a**k / factorial(k) for k in range(c))
    pc = (a**c / factorial(c)) * (c / (c - a)) / (s + (a**c / factorial(c)) * (c / (c - a)))
    return pc * svc_min / (c - a)

TICKET = dict(wash=35, lube=207, addon=180, store=22.7)  # PUBLIC: store basket (9M26 MD&A), wash (ADNOC full-value auto wash);
# PUBLIC-derived: lube from ADNOC price card (oil AED 79-231/4 L + AED 25 service + filter); add-on ASSUMPTION
CONV = dict(today=0.257, plan=0.266)                      # PUBLIC c-store conversion 9M26 25.7%, FY25 26.6% (applied to car-care visitors: ASSUMPTION)
econ = {}
for sc_ in ("today", "plan"):
    lam = sc_rates[sc_]["lam"]; tot = sum(lam.values())
    store = tot * CONV[sc_]; addon = lam["lube"] * H["attach"][sc_] + tot * H["walkin_tyre"]   # add-on + walk-in tyre/battery
    wash = lam["wash"] + lam["lube"] * H["lube_then_wash"][sc_]                                  # incl. lube customers who also wash
    txn = dict(wash=wash, lube=lam["lube"], store=store)
    rev = dict(wash=wash * TICKET["wash"], lube=lam["lube"] * TICKET["lube"], addon=addon * TICKET["addon"], store=store * TICKET["store"])
    econ[sc_] = dict(txn_h=round(sum(txn.values()), 1), rev_h=round(sum(rev.values())),
                     wash_txn_share=round(txn["wash"] / sum(txn.values()), 3),
                     lube_txn_share=round(txn["lube"] / sum(txn.values()), 3),
                     lube_rev_share=round((rev["lube"] + rev["addon"]) / sum(rev.values()), 3),
                     carcare_rev_share=round((rev["lube"] + rev["addon"] + rev["wash"]) / sum(rev.values()), 3),
                     wait_lube=round(erlang_c_wait(lam["lube"], H["lube_min"][sc_], H["lube_bays"]), 2),
                     wait_wash=round(erlang_c_wait(lam["wash"] + lam["lube"] * H["lube_then_wash"][sc_], H["wash_gap_min"], 1), 2),
                     wait_vic=round(erlang_c_wait(lam["vic"], H["vic_min"], H["vic_lanes"]), 2))
print("econ", econ)

# deck slide 17: volume vs revenue split of the 12-lever programme (expected values)
cc = [l for l in CC["levers"] if l["car_care"]]
cc_vol = sum(l["expected_m"] for l in cc); all_vol = sum(l["expected_m"] for l in CC["levers"])
cc_rev = sum(l["aed_rev_base_m"] for l in cc); all_rev = sum(l["aed_rev_base_m"] for l in CC["levers"])
deck = dict(cc_vol_share=round(cc_vol / all_vol, 3), cc_rev_share=round(cc_rev / all_rev, 3), cc_rev=round(cc_rev, 1), all_rev=round(all_rev, 1),
            waterfall=[dict(k=l["lever"].split()[0], name=l["lever"][len(l["lever"].split()[0]) + 1:], m=l["expected_m"], cc=l["car_care"]) for l in CC["levers"]])
print("deck", {k: v for k, v in deck.items() if k != "waterfall"})
out.update(econ=econ, ticket=TICKET, conv=CONV, deck=deck)
json.dump(out, open("twin_data.json", "w"), indent=1)

# ================= v3: forecourt (Oasis stores sit on ADNOC fuel stations)
# PUBLIC (Q3/9M 2026 MD&A): GCC c-store revenue AED 812m 9M; UAE basket AED 22.7; 389 UAE c-stores; conversion 25.7% (9M26), 26.6% (FY25)
store_txn_day = 812e6 / 22.7 / 0.75 / 389 / 365          # per store per day (GCC revenue ~96-100% UAE)
fuel_visits_day = store_txn_day / 0.257                   # DERIVED: conversion = store transactions / fuel visits
F = dict(busy_hour_share=(0.08, 0.06, 0.10),             # ASSUMPTION: share of daily visits in the busiest hour (verify: 1-h count)
         fill_min=(4, 3, 6), pumps=12, carcare_also_fuel=(0.40, 0.25, 0.60))
fuel_h = fuel_visits_day * F["busy_hour_share"][0]
fuel = dict(store_txn_day=round(store_txn_day), fuel_visits_day=round(fuel_visits_day), fuel_h=round(fuel_h),
            fuel_h_range=[round(fuel_visits_day * F["busy_hour_share"][1]), round(fuel_visits_day * F["busy_hour_share"][2])],
            fill_min=F["fill_min"][0], pumps=F["pumps"], also_fuel=F["carcare_also_fuel"][0])
for sc_ in ("today", "plan"):
    lam = sc_rates[sc_]["lam"]; cc_tot = sum(lam.values())
    fuel_only = fuel["fuel_h"]                                    # fuel-only visitors
    visitors = fuel_only + cc_tot                                 # car-care customers who also fuel are already in cc_tot
    store = visitors * CONV[sc_]
    wash = lam["wash"] + lam["lube"] * H["lube_then_wash"][sc_]
    addon = lam["lube"] * H["attach"][sc_] + cc_tot * H["walkin_tyre"]
    rev = dict(store=store * TICKET["store"], wash=wash * TICKET["wash"], lube=lam["lube"] * TICKET["lube"], addon=addon * TICKET["addon"])
    txn = store + wash + lam["lube"]
    econ[sc_].update(fc_txn_h=round(txn, 1), fc_rev_h=round(sum(rev.values())), fc_store_share=round(store / txn, 3),
                     fc_cc_rev_share=round((rev["wash"] + rev["lube"] + rev["addon"]) / sum(rev.values()), 3),
                     fc_visitors=round(visitors, 1), conv_point=round(visitors / 100, 2),
                     pump_util=round((fuel_only + cc_tot * F["carcare_also_fuel"][0]) * F["fill_min"][0] / (60 * F["pumps"]), 3))
print("fuel", fuel); print({k: {kk: v for kk, v in e.items() if kk.startswith(("fc", "conv", "pump"))} for k, e in econ.items()})
out.update(fuel=fuel, econ=econ)
json.dump(out, open("twin_data.json", "w"), indent=1)
