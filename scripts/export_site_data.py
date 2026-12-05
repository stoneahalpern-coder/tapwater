"""Turn water.json (output of process.py) into the files the website loads.

Usage: python3 scripts/export_site_data.py water.json data/
"""
import collections, json, sys

src, out = sys.argv[1], sys.argv[2].rstrip("/")
d = json.load(open(src))
S, Z = d["systems"], d["zips"]

rows = [json.dumps([p, s["n"], s["s"], s["st"], s["w"], s["l"], s["y"], s["r"], s["x"], s["hi"],
                    s["t"], s["lt"], s["src"]], separators=(",", ":")) for p, s in S.items()]
with open(f"{out}/systems.json", "w") as f:
    f.write("[\n" + ",\n".join(rows) + "\n]\n")

with open(f"{out}/zips.csv", "w") as f:
    f.write("zip,pwsids\n")
    for z in sorted(Z):
        f.write(z + "," + "|".join(Z[z]) + "\n")

nat = d["national"]
nat["det"] = collections.Counter(c for s in S.values() for c in s["r"]).most_common()
nat["any_pfas"] = sum(1 for s in S.values() if any(c != "lithium" for c in s["r"]))
json.dump(nat, open(f"{out}/national.json", "w"))
print(nat)
