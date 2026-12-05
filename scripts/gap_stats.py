"""Certification gap: how much of each system's measured PFAS falls outside the
NSF/ANSI 53/58 "Total PFAS" claim (PFOA, PFOS, PFHxS, PFNA, PFHpA, PFBS, PFDA).

Usage: python3 scripts/gap_stats.py water.json
"""
import json, sys

TOTAL_PFAS = {"PFOA", "PFOS", "PFHxS", "PFNA", "PFHpA", "PFBS", "PFDA"}
S = json.load(open(sys.argv[1]))["systems"]
val = lambda v: v[0] if v[0] is not None else v[1]  # worst location average, else max

def split(s):
    r = {c: val(v) for c, v in s["r"].items() if c != "lithium"}
    tot = sum(r.values())
    unc = sum(x for c, x in r.items() if c not in TOTAL_PFAS)
    return r, tot, unc

pf = [s for s in S.values() if any(c != "lithium" for c in s["r"])]
rows = [split(s) for s in pf]
n = len(pf)
any_u = sum(1 for r, t, u in rows if any(c not in TOTAL_PFAS for c in r))
maj = sum(1 for r, t, u in rows if t and u / t > 0.5)
all_u = sum(1 for r, t, u in rows if t and u == t)
over = [s for s in pf if s["x"]]
over_u = sum(1 for s in over if any(c not in TOTAL_PFAS and c != "lithium" for c in s["r"]))
print(f"Systems with any PFAS detected: {n}")
print(f"  at least one uncovered PFAS: {any_u} ({any_u/n:.1%})")
print(f"  uncovered PFAS are most of the amount: {maj} ({maj/n:.1%})")
print(f"  every PFAS uncovered: {all_u} ({all_u/n:.1%})")
print(f"Over a 2024 limit: {len(over)}; also with uncovered PFAS: {over_u}")
