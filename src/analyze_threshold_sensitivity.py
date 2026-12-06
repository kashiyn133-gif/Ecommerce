from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
segments=pd.read_csv(ROOT/"data/processed/m4_m6_segments.csv")
dimensions=["customer_state","purchase_month","category_segment"]
rows=[]
sections=["# M4 Low-Volume Threshold Sensitivity","", "Rankings compare eligible delivered-order cutoffs of 30 and 50. This checks whether low-volume groups drive the prioritized list; it does not prove a cause.", ""]
for dim in dimensions:
    g=segments[segments.dimension.eq(dim)].dropna(subset=["on_time_rate_pct"]).copy()
    sections += [f"## {dim.replace('_',' ').title()}", ""]
    sets={}
    for cutoff in (30,50):
        kept=g[g.eligible_delivered.ge(cutoff)].sort_values(["on_time_rate_pct","eligible_delivered"],ascending=[True,False])
        top=kept.head(5)
        sets[cutoff]=set(top.segment.astype(str))
        rows += [{"dimension":dim,"minimum_eligible_orders":cutoff,"rank":i+1,"segment":r.segment,
                  "eligible_delivered":int(r.eligible_delivered),"on_time_rate_pct":float(r.on_time_rate_pct)}
                 for i,r in enumerate(top.itertuples())]
        sections += [f"At minimum n={cutoff}, {len(kept)} groups qualify; lowest-rate groups:"]
        sections += [f"- {r.segment}: {r.on_time_rate_pct:.2f}% on time, n={int(r.eligible_delivered)}" for r in top.itertuples()]
        sections += [""]
    overlap=len(sets[30]&sets[50])
    sections += [f"Top-five overlap between thresholds: {overlap}/5.", ""]
pd.DataFrame(rows).to_csv(ROOT/"data/processed/m4_m6_threshold_sensitivity.csv",index=False)
(ROOT/"reports/m4_m6_threshold_sensitivity.md").write_text("\n".join(sections),encoding="utf-8")
print("\n".join(sections))
print("Saved data/processed/m4_m6_threshold_sensitivity.csv")
