from pathlib import Path
import json
import pandas as pd
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"data"/"processed"; RAW=ROOT/"data"/"raw"; REPORTS=ROOT/"reports"; FIG=REPORTS/"figures"; NB=ROOT/"notebooks"
d=pd.read_csv(P/"m4_m6_order_level.csv",low_memory=False)
for c in ["eligible_delivered","on_time","late","canceled"]: d[c]=d[c].fillna(False).astype(bool)
d["order_purchase_timestamp"]=pd.to_datetime(d["order_purchase_timestamp"],errors="coerce")
d["customer_state"]=d["customer_state"].fillna("Unknown")
d["category_segment"]=d["category_segment"].fillna("No order item")
d["purchase_weekday"]=d["order_purchase_timestamp"].dt.day_name().fillna("Unknown")
d["purchase_month"]=d["order_purchase_timestamp"].dt.to_period("M").astype("string").fillna("Unknown")
d["delivery_for_kpi"]=d["delivery_days"].where(d["eligible_delivered"])
# Basket value is listed item prices summed by order; freight is excluded.
items=pd.read_csv(RAW/"olist_order_items_dataset.csv",usecols=["order_id","price"])
d["order_value"]=d["order_id"].map(items.groupby("order_id")["price"].sum())
d["order_value_band"]=pd.qcut(d["order_value"],3,labels=["Low","Middle","High"],duplicates="drop").astype("string").fillna("No order item/value")
sp=P/"m4_m6_segments.csv"; seg=pd.read_csv(sp,low_memory=False)
dims={"customer_state":"customer_state","purchase_weekday":"purchase_weekday","purchase_month":"purchase_month","category_segment":"category_segment"}
eligible=d[d["eligible_delivered"]]
for dim,col in dims.items():
    means=eligible.assign(segment=eligible[col].fillna("Unknown")).groupby("segment")["delivery_days"].mean()
    mask=seg["dimension"].eq(dim); seg.loc[mask,"avg_delivery_days"]=seg.loc[mask,"segment"].map(means)
g=d.assign(segment=d["order_value_band"]).groupby("segment").agg(
 order_count=("order_id","size"),eligible_delivered=("eligible_delivered","sum"),on_time_orders=("on_time","sum"),
 late_orders=("late","sum"),canceled_orders=("canceled","sum"),avg_delay_days=("delay_for_kpi","mean"),
 avg_delivery_days=("delivery_for_kpi","mean"),avg_processing_days=("processing_for_kpi","mean"),
 avg_transit_days=("transit_for_kpi","mean")).reset_index()
g["on_time_rate_pct"]=g["on_time_orders"]/g["eligible_delivered"]*100
g["cancellation_rate_pct"]=g["canceled_orders"]/g["order_count"]*100
g["low_volume_lt30"]=g["eligible_delivered"]<30; g["dimension"]="order_value_band"
for c in seg.columns:
    if c not in g.columns:g[c]=pd.NA
g=g[seg.columns]; seg=pd.concat([seg,g],ignore_index=True)
for dim in list(dims)+["order_value_band"]:
    s=seg[seg.dimension.eq(dim)]
    assert int(s.order_count.sum())==len(d),f"{dim} order count mismatch"
    assert int(s.eligible_delivered.sum())==int(d.eligible_delivered.sum()),f"{dim} eligible count mismatch"
seg.to_csv(sp,index=False)
def outcome(r):
    if r["eligible_delivered"]:return "On-time" if r["on_time"] else "Late"
    if r["order_status"]=="canceled":return "Canceled"
    return "Other / not eligible"
d["delivery_outcome"]=d.apply(outcome,axis=1)
rating=d.groupby("delivery_outcome",sort=False).agg(orders=("order_id","size"),rated_orders=("review_score_latest","count"),
 mean_rating=("review_score_latest","mean"),median_rating=("review_score_latest","median")).reset_index()
rating["interpretation"]="Descriptive association; not evidence of causation."
rating.to_csv(P/"m4_m6_rating_association.csv",index=False)
plot=rating[rating.delivery_outcome.isin(["On-time","Late","Canceled"])]
fig,ax=plt.subplots(figsize=(7.5,4.5)); colors=["#147D78" if x=="On-time" else "#B9654B" for x in plot.delivery_outcome]
bars=ax.bar(plot.delivery_outcome,plot.mean_rating,color=colors,width=.58)
for bar,r in zip(bars,plot.itertuples()):ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+.08,f"{r.mean_rating:.2f}/5 (n={int(r.rated_orders):,})",ha="center",fontsize=9)
ax.set_ylim(0,5);ax.set_ylabel("Mean latest review score (1-5)");ax.set_title("Review scores by delivery outcome")
ax.spines[["top","right"]].set_visible(False);fig.tight_layout();fig.savefig(FIG/"12_m4_rating_by_delivery_outcome.png",dpi=180);plt.close(fig)
overall=eligible.on_time.mean()*100
candidates=seg[seg.dimension.isin(["customer_state","purchase_month","category_segment","order_value_band"])&~seg.low_volume_lt30.fillna(False)].copy()
candidates["gap_vs_overall_pp"]=candidates.on_time_rate_pct-overall
candidates["confidence"]=candidates.eligible_delivered.map(lambda n:"High" if n>=1000 else "Medium" if n>=100 else "Low")
top=candidates.nsmallest(8,"on_time_rate_pct")
def action(r):
    if r.dimension=="purchase_month":return ("Split processing from transit; inspect peak workload.","On-time %, late %, mean processing/transit days, eligible order count")
    if r.dimension=="customer_state":return ("Review city/category mix and validate local hand-offs.","On-time %, mean delivery days, eligible order count")
    if r.dimension=="category_segment":return ("Review handling and category mix; treat small groups as exploratory.","On-time %, late %, mean delivery days, eligible order count")
    return ("Compare basket-value cohorts and category mix.","On-time %, cancellation %, mean delay, eligible order count")
rows=[]
for r in top.itertuples():
    a,m=action(r);rows.append(f"| {r.dimension} | {r.segment} | {r.on_time_rate_pct:.2f} | {int(r.eligible_delivered):,} | {r.gap_vs_overall_pp:.2f} | {r.confidence} | {a} | {m} |")
table="| dimension | segment | on-time (%) | eligible orders | gap vs overall (pp) | confidence | suggested action | follow-up metric |\n|---|---|---:|---:|---:|---|---|---|\n"+"\n".join(rows)
rrows="\n".join(f"| {r.delivery_outcome} | {int(r.rated_orders):,} | {r.mean_rating:.2f} | {r.median_rating:.0f} |" for r in rating.itertuples() if r.delivery_outcome in ["On-time","Late","Canceled"])
report=f"""# M4 Prioritized Delay Findings

Overall on-time: **{overall:.2f}%** ({int(d.on_time.sum()):,}/{int(eligible.shape[0]):,} eligible delivered orders). Cancellation: **{d.canceled.sum()/len(d)*100:.2f}%** ({int(d.canceled.sum()):,}/{len(d):,} orders). Unavailable orders are separate.

## Prioritized issues and follow-up

{table}

Confidence is a sample-size guide, not proof of cause. State is customer destination, not a verified route. Negative average delay means early delivery on average and may hide a late tail. Groups below 30 eligible delivered orders are excluded from rankings.

## Rating association

| delivery outcome | rated orders | mean rating (1-5) | median rating |
|---|---:|---:|---:|
{rrows}

Rated on-time orders have a higher mean score than rated late or canceled orders in this dataset. This is an association, not evidence delivery timing caused the rating difference. Orders without reviews are excluded from rating averages.

## Robustness and recommendations

The 30-vs-50 threshold comparison retained all five leading state and month groups and four of five category groups. Excluding M2 long-delivery flags is sensitivity-only; flagged orders remain in the headline KPI.

1. Investigate the lowest high-volume months by separating processing from transit time; track both with eligible order counts.
2. Review low-rate states alongside city and category mix before selecting operational follow-up.
3. Compare rankings with long-delivery flags excluded and at a 50-order threshold; keep primary KPI values unchanged.
4. Do not infer carrier or distance performance; those fields are unavailable.
5. Monitor on-time and cancellation rates with denominators and descriptive language.
"""
(REPORTS/"m4_m6_prioritized_issue_list.md").write_text(report,encoding="utf-8")
def nb(c):return {"cells":c,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}},"nbformat":4,"nbformat_minor":5}
def md(s):return {"cell_type":"markdown","metadata":{},"source":s.splitlines(keepends=True)}
def code(s):return {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":s.splitlines(keepends=True)}
n3=nb([md("# M4 Segment Comparison\nRun python src/build_m4_m6_outputs.py, then python src/complete_m4_m6_analysis.py from project root. Order value is summed item price (freight excluded), split into tertiles.\n"),
code("import pandas as pd\nfrom pathlib import Path\nroot=Path('..')\nsegments=pd.read_csv(root/'data/processed/m4_m6_segments.csv')\norders=pd.read_csv(root/'data/processed/m4_m6_order_level.csv')\nfor dim in ['customer_state','purchase_weekday','purchase_month','category_segment','order_value_band']:\n g=segments[segments.dimension.eq(dim)]\n assert g.order_count.sum()==len(orders),f'{dim}: order count mismatch'\n assert g.eligible_delivered.sum()==orders.eligible_delivered.sum(),f'{dim}: eligible count mismatch'\n print(dim,int(g.order_count.sum()),int(g.eligible_delivered.sum()))"),
code("display(segments.sort_values(['dimension','eligible_delivered'],ascending=[True,False]).groupby('dimension',group_keys=False).head(10))"),
code("display(segments[segments.dimension.eq('purchase_month')].sort_values('on_time_rate_pct').head(10))")])
n4=nb([md("# M4 Delay Patterns and Robustness\nRun the segment outputs first as described in 03_segments.ipynb. Review scores show associations only and include rated orders only.\n"),
code("import pandas as pd\nfrom pathlib import Path\nroot=Path('..')/'data/processed'\nratings=pd.read_csv(root/'m4_m6_rating_association.csv')\nrobustness=pd.read_csv(root/'m4_m6_robustness.csv')\nthresholds=pd.read_csv(root/'m4_m6_threshold_sensitivity.csv')"),
code("display(ratings[ratings.delivery_outcome.isin(['On-time','Late','Canceled'])])"),
code("display(robustness)"),
code("display(thresholds.sort_values(['dimension','minimum_eligible_orders','rank']))"),
md("Long-delivery exclusion is sensitivity-only and does not change the headline KPI. Compare counts with rates; avoid causal claims.")])
(NB/"03_segments.ipynb").write_text(json.dumps(n3,indent=2),encoding="utf-8")
(NB/"04_delay_patterns.ipynb").write_text(json.dumps(n4,indent=2),encoding="utf-8")
print("M4 outputs updated")
print(rating[rating.delivery_outcome.isin(["On-time","Late","Canceled"])].to_string(index=False))
print("Segment totals reconcile for states, weekdays, months, categories, and value bands.")
