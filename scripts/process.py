"""Process EPA UCMR 5 (final, Aug 2026 release) into a compact ZIP lookup.

Method mirrors EPA's July 2026 Data Summary, Table 4:
- location = PWSID + FacilityID + SamplePointID (all entry points)
- nondetects counted as 0
- a "full set" = 2 results (ground water, GW) or 4 results (SW, GU, MX)
- location average compared to MCL using EPA rounding:
  PFOA/PFOS avg >= 0.00405 ug/L; PFHxS/PFNA/HFPO-DA avg >= 0.015 ug/L;
  HI avg >= 1.5 with >=2 HI PFAS at/above MRL.
"""
import json, sys
import pandas as pd

SRC = sys.argv[1]
OUT = sys.argv[2]

df = pd.read_csv(f"{SRC}/UCMR5_All.txt", sep="\t", encoding="latin1", dtype=str)
df["val"] = pd.to_numeric(df["AnalyticalResultValue"], errors="coerce")
df.loc[df["AnalyticalResultsSign"] == "<", "val"] = 0.0
df["det"] = df["AnalyticalResultsSign"] == "="
df["loc"] = df["PWSID"] + "|" + df["FacilityID"] + "|" + df["SamplePointID"]

# ---- location-level averages (EPA Table 4 replication) ----
HBWC = {"PFHxS": 0.010, "PFNA": 0.010, "HFPO-DA": 0.010, "PFBS": 2.0}  # ug/L
MCL_TEST = {"PFOA": 0.00405, "PFOS": 0.00405, "PFHxS": 0.015, "PFNA": 0.015, "HFPO-DA": 0.015}

need = {"GW": 2}
loc_type = df.groupby("loc")["FacilityWaterType"].first()

g = df.groupby(["loc", "Contaminant"]).agg(n=("val", "size"), mean=("val", "mean"),
                                         mx=("val", "max"), ndet=("det", "sum")).reset_index()
g["wt"] = g["loc"].map(loc_type)
g["need"] = g["wt"].map(lambda t: need.get(t, 4))
g["full"] = g["n"] >= g["need"]
g["PWSID"] = g["loc"].str.split("|").str[0]

# HI per location: average of per-event HI (sum of HQs per sample event)
hi_rows = df[df["Contaminant"].isin(HBWC)].copy()
hi_rows["hq"] = hi_rows["val"] / hi_rows["Contaminant"].map(HBWC)
ev = hi_rows.groupby(["loc", "SampleEventCode"]).agg(hi=("hq", "sum")).reset_index()
hi_loc = ev.groupby("loc").agg(hi=("hi", "mean"), n=("hi", "size")).reset_index()
hi_loc["wt"] = hi_loc["loc"].map(loc_type)
hi_loc["full"] = hi_loc["n"] >= hi_loc["wt"].map(lambda t: need.get(t, 4))
ndet_hi = hi_rows[hi_rows["det"]].groupby("loc")["Contaminant"].nunique()
hi_loc["hi_det_n"] = hi_loc["loc"].map(ndet_hi).fillna(0)
hi_loc["PWSID"] = hi_loc["loc"].str.split("|").str[0]

# ---- system-level summary ----
sysinfo = df.groupby("PWSID").agg(name=("PWSName", "first"), size=("Size", "first"),
                                  state=("State", "first"),
                                  wtypes=("FacilityWaterType", lambda s: sorted(set(s))),
                                  nloc=("loc", "nunique"),
                                  first=("CollectionDate", "min")).reset_index()
dates = pd.to_datetime(df["CollectionDate"], format="%m/%d/%Y", errors="coerce")
df["year"] = dates.dt.year
yrs = df.groupby("PWSID")["year"].agg(["min", "max"])

# per system, per contaminant: worst location average (full sets only), overall max, detect counts
full = g[g["full"]]
worst_avg = full.groupby(["PWSID", "Contaminant"])["mean"].max()
overall = g.groupby(["PWSID", "Contaminant"]).agg(mx=("mx", "max"), ndet=("ndet", "sum"), n=("n", "sum"))

hi_full = hi_loc[hi_loc["full"]]
hi_worst = hi_full.groupby("PWSID").apply(
    lambda x: pd.Series({"hi": x["hi"].max(),
                         "hi_exceed": bool(((x["hi"] >= 1.5) & (x["hi_det_n"] >= 2)).any())}),
    include_groups=False)

# additional data elements
a = pd.read_csv(f"{SRC}/UCMR5_AddtlDataElem.txt", sep="\t", encoding="latin1", dtype=str)
def codes(elem):
    s = a[a["AdditionalDataElement"] == elem].groupby("PWSID")["Response"].agg(lambda r: sorted(set(r)))
    return s
pfas_treat = codes("PFASTreatment")
src_detail = codes("PotentialPFASSourcesDetail")
li_treat = codes("LithiumTreatment")

systems = {}
for _, r in sysinfo.iterrows():
    p = r["PWSID"]
    res = {}
    if p in overall.index.get_level_values(0):
        for c, row in overall.loc[p].iterrows():
            if row["ndet"] == 0:
                continue
            avg = worst_avg.get((p, c))
            res[c] = [round(float(avg) * 1000, 2) if avg is not None and pd.notna(avg) else None,
                      round(float(row["mx"]) * 1000, 2), int(row["ndet"]), int(row["n"])]
    ex = []
    for c, thr in MCL_TEST.items():
        v = worst_avg.get((p, c))
        if v is not None and pd.notna(v) and v >= thr:
            ex.append(c)
    hi = None
    if p in hi_worst.index:
        hi = round(float(hi_worst.loc[p, "hi"]), 3)
        if hi_worst.loc[p, "hi_exceed"]:
            ex.append("HI")
    systems[p] = {
        "n": r["name"], "s": r["size"], "st": r["state"], "w": r["wtypes"], "l": int(r["nloc"]),
        "y": [int(yrs.loc[p, "min"]), int(yrs.loc[p, "max"])],
        "r": res, "x": ex, "hi": hi,
        "t": [c for c in pfas_treat.get(p, []) if c != "NMT"],
        "lt": [c for c in li_treat.get(p, []) if c != "NMT"],
        "src": src_detail.get(p, []),
    }

z = pd.read_csv(f"{SRC}/UCMR5_ZIPCodes.txt", sep="\t", dtype=str)
z["ZIPCODE"] = z["ZIPCODE"].str.strip().str[:5].str.zfill(5)
zipmap = z.groupby("ZIPCODE")["PWSID"].agg(lambda s: sorted(set(x for x in s if x in systems))).to_dict()
zipmap = {k: v for k, v in zipmap.items() if v and k.isdigit()}

# ---- verification: replicate EPA Table 4 for large systems ----
large = set(sysinfo.loc[sysinfo["size"] == "L", "PWSID"])
large_full = set(full[full["PWSID"].isin(large) & full["Contaminant"].isin(["PFOA", "PFOS"])]["PWSID"])
large_ex = {p for p in large if systems[p]["x"]}
print("Large systems with full set (PFOA/PFOS):", len(large_full), "| EPA: 4,276-4,277")
print("Large systems with >=1 avg > MCL:", len(large_ex), "| EPA: 662")
for c in ["PFOS", "PFOA", "PFHxS", "PFNA", "HFPO-DA", "HI"]:
    print(f"  large {c}:", sum(1 for p in large if c in systems[p]["x"]))
small = set(sysinfo.loc[sysinfo["size"] == "S", "PWSID"])
print("Small (<=10k) systems with >=1 exceed:", sum(1 for p in small if systems[p]["x"]), "| EPA medium+small: 419+55=474")
print("Systems:", len(systems), "ZIPs:", len(zipmap))

# national context numbers for the page
nat = {
    "systems": len(systems),
    "zips": len(zipmap),
    "any_exceed": sum(1 for p in systems if systems[p]["x"]),
    "pfoa_pfos_exceed": sum(1 for p in systems if set(systems[p]["x"]) & {"PFOA", "PFOS"}),
    "only_rescinded_exceed": sum(1 for p in systems if systems[p]["x"] and not (set(systems[p]["x"]) & {"PFOA", "PFOS"})),
    "li_over_hrl": sum(1 for p in systems if "lithium" in systems[p]["r"] and systems[p]["r"]["lithium"][1] >= 15000),
}
print(nat)
json.dump({"systems": systems, "zips": zipmap, "national": nat}, open(OUT, "w"), separators=(",", ":"))
