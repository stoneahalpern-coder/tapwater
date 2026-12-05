# Tap Water PFAS Check

Enter a ZIP code and see what EPA measured in the water systems that serve it: 29 PFAS "forever chemicals" and lithium, compared to federal limits, with what the science says about each one and the filter certification that matches your results.

Built by Stone Halpern for the AI-Augmented Policy Project at the RAND School of Public Policy, December 2026.

**No sponsorship. No affiliate links.** Product examples are there because their certifications match the results, and nobody paid for placement. You can check the code yourself.

## Data

- **Source:** EPA, Fifth Unregulated Contaminant Monitoring Rule (UCMR 5) Occurrence Data, final release (files dated August 27, 2026). Download "UCMR 5 Occurrence Data Text Files (zip)" from https://www.epa.gov/dwucmr/occurrence-data-unregulated-contaminant-monitoring-rule
- 1,992,001 sample results from 10,313 public water systems, collected 2023 to 2025, plus EPA's list of ZIP codes each system serves.
- SHA-256 of the zip used: `ff8a6bf937823cdd75295d02f662966e8473eececb47190c406b9de53b2b6389`

## Method

Averages follow EPA's method in its July 2026 UCMR 5 Data Summary (Table 4). Each sampling point's results are averaged, with non-detects counted as zero. A full set is 2 results for groundwater and 4 for surface water. The worst sampling point is shown, compared to the April 2024 limits using EPA's rounding rules.

## Verification

Running the scripts reproduces EPA's own published numbers exactly:

| Check | This repo | EPA Data Summary |
|---|---|---|
| Large systems above at least one 2024 limit | 662 | 662 |
| Smaller systems above at least one 2024 limit | 474 | 419 + 55 |
| Systems with lithium above the screening level | 2,747 | 2,747 |
| Systems with any PFAS detected | 3,595 | 3,595 |

## Reproduce it

```
unzip ucmr5-occurrence-data.zip -d ucmr
python3 scripts/process.py ucmr water.json
python3 scripts/export_site_data.py water.json data/
python3 scripts/gap_stats.py water.json
```

`gap_stats.py` prints the certification gap numbers used in the policy brief.

Needs Python 3 and pandas. `process.py` prints the verification checks above.

## Health information sources

- IARC Monograph 135 (2023): PFOA carcinogenic to humans, PFOS possibly carcinogenic
- EPA 2022 PFAS health advisories and the 2024 PFAS drinking water rule
- EPA IRIS toxicological reviews of PFBA and PFHxA
- ATSDR Toxicological Profile for Perfluoroalkyls (human half-lives)
- EPA UCMR 5 technical fact sheet on lithium

The health notes describe what studies have found. They are not a diagnosis.

## Limits

- UCMR 5 results do not determine legal compliance.
- Samples are from 2023 to 2025. A utility may have added treatment since.
- ZIP codes list the areas a system serves, not exact boundaries. If several systems appear, match the one on your water bill.
- Systems serving under 3,300 people were only sampled, and private wells are not covered.
- Lead is not part of UCMR 5. It mostly comes from a home's own pipes.
- Filter certifications change by model. Confirm the exact model in the NSF, IAPMO or WQA listing before buying.

## Policy status

In May 2026 EPA proposed to keep the PFOA and PFOS limits (4 ppt) but allow utilities until 2031 to comply, and to repeal the limits for PFHxS, PFNA, GenX and the Hazard Index. Comment closed July 20, 2026. Neither proposal was final as of December 2026.
