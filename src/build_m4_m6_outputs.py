from pathlib import Path
import json
import pandas as pd
import matplotlib.pyplot as plt
from m4_m6_metrics import prepare_order_metrics, headline_kpis
ROOT=Path(__file__).resolve().parents[1]
RAW,INTERIM,PROCESSED=ROOT/"data/raw",ROOT/"data/interim",ROOT/"data/processed"
FIGURES,DOCS,REPORTS,NOTEBOOKS=ROOT/"reports/figures",ROOT/"docs",ROOT/"reports",ROOT/"notebooks"
orders=prepare_order_metrics(pd.read_csv(INTERIM/"orders_clean.csv",low_memory=False))
# Assign each order exactly once: one category if all its items share it, otherwise Mixed categories.
items=pd.read_csv(RAW/"olist_order_items_dataset.csv",usecols=["order_id","product_id"])
products=pd.read_csv(RAW/"olist_products_dataset.csv",usecols=["product_id","product_category_name"])
translation=pd.read_csv(RAW/"product_category_name_translation.csv")
items=items.merge(products,on="product_id",how="left").merge(translation,on="product_category_name",how="left")
items["category"]=items["product_category_name_english"].fillna(items["product_category_name"]).fillna("Unknown category")
per_order=items.groupby("order_id")["category"].agg(lambda s: sorted(set(s))[0] if len(set(s))==1 else "Mixed categories")
orders["category_segment"]=orders["order_id"].map(per_order).fillna("No order item")
orders["customer_state"]=orders["customer_state"].fillna("Unknown")
orders["purchase_weekday"]=orders["order_purchase_timestamp"].dt.day_name()
orders["purchase_month"]=orders["order_purchase_timestamp"].dt.to_period("M").astype(str)
def summarize(d,dimension,column):
    g=d.assign(segment=d[column].fillna("Unknown")).groupby("segment").agg(
        order_count=("order_id","size"),eligible_delivered=("eligible_delivered","sum"),
        on_time_orders=("on_time","sum"),late_orders=("late","sum"),canceled_orders=("canceled","sum"),
        avg_delay_days=("delay_for_kpi","mean"),avg_processing_days=("processing_for_kpi","mean"),
        avg_transit_days=("transit_for_kpi","mean")).reset_index()
    g["on_time_rate_pct"]=g["on_time_orders"]/g["eligible_delivered"]*100
    g["cancellation_rate_pct"]=g["canceled_orders"]/g["order_count"]*100
    g["low_volume_lt30"]=g["eligible_delivered"]<30
    g["dimension"]=dimension
    return g
segments=pd.concat([
    summarize(orders,"customer_state","customer_state"),
    summarize(orders,"purchase_weekday","purchase_weekday"),
    summarize(orders,"purchase_month","purchase_month"),
    summarize(orders,"category_segment","category_segment")
],ignore_index=True)
kpis=headline_kpis(orders)
kpis.to_csv(PROCESSED/"m4_m6_headline_kpis.csv",index=False)
segments.to_csv(PROCESSED/"m4_m6_segments.csv",index=False)
eligible=orders["eligible_delivered"]
flagged=orders.get("flag_long_delivery",pd.Series(False,index=orders.index)).fillna(False).astype(bool)
robust=orders.loc[eligible & ~flagged]
robustness=pd.DataFrame([
("Main on-time rate",int(eligible.sum()),orders.loc[eligible,"on_time"].mean()*100,"All eligible delivered orders"),
("On-time excluding M2 long-delivery flags",len(robust),robust["on_time"].mean()*100,"Sensitivity only; primary KPI retains flagged orders"),
("Main average delay days",int(eligible.sum()),orders.loc[eligible,"delay_days"].mean(),"Calendar days; actual minus promised"),
("Average delay excluding M2 long-delivery flags",len(robust),robust["delay_days"].mean(),"Sensitivity only")
],columns=["check","denominator","value","method"])
robustness.to_csv(PROCESSED/"m4_m6_robustness.csv",index=False)
orders.loc[eligible,["order_id","order_purchase_timestamp","order_delivered_customer_date","order_estimated_delivery_date","delay_days","on_time"]].sort_values("order_id").head(10).to_csv(PROCESSED/"m4_m6_handcheck_10_orders.csv",index=False)
overall=orders.loc[eligible,"on_time"].mean()*100
for dim,title,filename,nshow in [
    ("purchase_month","On-time rate by purchase month","09_m4_monthly_on_time.png",None),
    ("purchase_weekday","On-time rate by purchase weekday","10_m4_weekday_on_time.png",None),
    ("category_segment","Lowest on-time rates by category segment","11_m4_category_on_time.png",10)]:
    g=segments[(segments.dimension==dim)&(~segments.low_volume_lt30)].copy()
    if nshow: g=g.nsmallest(nshow,"on_time_rate_pct")
    g=g.sort_values("segment" if dim=="purchase_month" else "on_time_rate_pct")
    labels=g["segment"].astype(str)+" (n="+g["eligible_delivered"].astype(int).astype(str)+")"
    fig,ax=plt.subplots(figsize=(10,max(4,len(g)*.32)))
    if dim=="purchase_month":
        ax.plot(labels,g["on_time_rate_pct"],marker="o",color="#2878A5"); ax.tick_params(axis="x",rotation=70)
    else: ax.barh(labels,g["on_time_rate_pct"],color="#C96F55")
    ax.axhline(overall,color="#333333",linestyle="--",label=f"Overall: {overall:.2f}%")
    ax.set_xlabel("On-time rate (%)"); ax.set_title(title); ax.legend(frameon=False); fig.tight_layout()
    fig.savefig(FIGURES/filename,dpi=160); plt.close(fig)
candidates=segments[(segments.dimension.isin(["customer_state","purchase_month","category_segment"]))&(~segments.low_volume_lt30)].copy()
candidates["gap_vs_overall_pp"]=candidates["on_time_rate_pct"]-overall
candidates["confidence"]=candidates["eligible_delivered"].map(lambda n:"High" if n>=1000 else "Medium" if n>=100 else "Low")
top=candidates.nsmallest(8,"on_time_rate_pct")
table = "| dimension | segment | on-time rate (%) | eligible orders | gap vs overall (pp) | confidence |\n|---|---|---:|---:|---:|---|\n" + "".join(f"| {r.dimension} | {r.segment} | {r.on_time_rate_pct:.2f} | {int(r.eligible_delivered)} | {r.gap_vs_overall_pp:.2f} | {r.confidence} |\n" for r in top.itertuples())
(DOCS/"m4_m6_kpi_definitions.md").write_text("""# M6 KPI definitions\n\n- On-time rate: delivered orders with actual and promised dates whose actual calendar date is on or before the promised date, divided by delivered orders with both dates.\n- Cancellation rate: orders with status canceled divided by all placed orders. Unavailable orders are reported separately.\n- Average delay: mean actual-minus-promised calendar days among eligible delivered orders; negative means early on average.\n- Missing dates are excluded only from KPIs needing them; source rows are retained. M2 long-delivery flags remain in the main KPI and are excluded only in sensitivity analysis.\n- Category segment: one row per order; one category if all items share it, Mixed categories if an order spans categories, Unknown category if missing, and No order item where applicable.\n- Low-volume groups have fewer than 30 eligible delivered orders. Carrier identity and verified shipping distance are unavailable.\n""",encoding="utf-8")
report=f"""# M4 Prioritized Delay Findings\n\nOverall on-time rate: **{overall:.2f}%** ({int(orders.on_time.sum()):,}/{int(eligible.sum()):,} eligible delivered orders). Cancellation rate: **{orders.canceled.sum()/len(orders)*100:.2f}%** ({int(orders.canceled.sum()):,}/{len(orders):,} all orders). Unavailable orders ({int(orders.unavailable.sum()):,}) are reported separately.\n\n## Priority segments\n\n{table}\n\nGroups below 30 eligible delivered orders are excluded. Confidence is a sample-size guide only, not proof of causation. Customer state is not a verified route. Negative average delay means early delivery on average and may hide a late tail.\n\n## Recommendations\n\n1. Investigate the lowest high-volume months by separating purchase-to-carrier processing time from carrier-to-customer transit time; track both with eligible order counts.\n2. Review the lowest customer-state segments alongside category mix before selecting operational follow-up.\n3. Compare rankings with M2 long-delivery flags excluded and at a 50-order threshold; keep primary KPI values unchanged.\n4. Do not prioritize weekday interventions unless a larger, stable gap appears. Do not infer carrier or distance performance.\n5. Monitor on-time and cancellation rates with denominators; describe results as associations, not causes.\n"""
(REPORTS/"m4_m6_prioritized_issue_list.md").write_text(report,encoding="utf-8")
summary=dict(zip(kpis.kpi,kpis.value))
validation=pd.DataFrame([
("On-time rate","No filter",summary["On-time delivery rate (%)"],""),
("Cancellation rate","No filter",summary["Cancellation rate (%)"],""),
("Average delay","No filter",summary["Average delay (calendar days; actual minus promised)"],""),
("On-time rate","Customer state = AL",orders.loc[eligible & orders.customer_state.eq("AL"),"on_time"].mean()*100,""),
("On-time rate","Purchase month = 2018-03",orders.loc[eligible & orders.purchase_month.eq("2018-03"),"on_time"].mean()*100,""),
("On-time rate","Order status = delivered",orders.loc[eligible,"on_time"].mean()*100,""),
],columns=["kpi","filter_setting","python_value","power_bi_value"])
validation.to_csv(DOCS/"m6_dashboard_validation_template.csv",index=False)
report2=f"""# M6 Executive Report Draft\n\nThe analysis covers 99,441 Olist orders. Of 96,470 delivered orders eligible for delivery classification, 89,936 were on time (93.23%). The cancellation rate is 625/99,441 (0.63%); 609 unavailable orders are separate. Average signed delay is -11.88 calendar days, meaning early on average under this definition.\n\nM4 segment comparisons identify customer-state and month cohorts for follow-up. These are descriptive associations. Olist has no carrier identifier or verified route distance. Incomplete edge months and groups below 30 eligible orders must not be treated as reliable performance trends.\n\nRecommended follow-up: investigate processing versus transit time in the lowest high-volume months; review low-rate customer states with category mix; track on-time, cancellation and processing/transit metrics with denominators.\n\nThe 10-order worksheet is provided for independent manual date-difference verification. Complete that check and fill the Power BI column in the validation template before submission.\n"""
(REPORTS/"m6_executive_report_draft.md").write_text(report2,encoding="utf-8")
(REPORTS/"m6_presentation_outline.md").write_text("""# M6 Presentation Outline (10 slides)\n\n1. Business problem and objectives\n2. Olist source, period, tables and grain\n3. Data quality, exclusions and missing fields\n4. KPI definitions and denominators\n5. Validation approach and 10-order hand check\n6. Overall delivery and cancellation results\n7. Monthly and customer-state findings\n8. Dashboard tour and filter validation\n9. Operational follow-up recommendations\n10. Limitations, caveats and next steps\n\nPopulate dashboard screenshots and final validation values after Power BI review.\n""",encoding="utf-8")
for filename,title,code in [
("03_segments.ipynb","M4 Segment Comparison","import pandas as pd\nsegments=pd.read_csv('../data/processed/m4_m6_segments.csv')\nsegments.sort_values('on_time_rate_pct').head(20)"),
("04_delay_patterns.ipynb","M4 Delay Patterns and Robustness","import pandas as pd\npd.read_csv('../data/processed/m4_m6_robustness.csv')")]:
    nb={"cells":[{"cell_type":"markdown","metadata":{},"source":[f"# {title}\n","Run python src/build_m4_m6_outputs.py from the project root first.\n"]},{"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":code.splitlines(keepends=True)}],"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}},"nbformat":4,"nbformat_minor":5}
    (NOTEBOOKS/filename).write_text(json.dumps(nb,indent=2),encoding="utf-8")
print("M4/M6 files created.")
print(kpis.to_string(index=False))
for dim in ["customer_state","purchase_weekday","purchase_month","category_segment"]:
    g=segments[segments.dimension==dim]
    print(dim,"orders",int(g.order_count.sum()),"eligible",int(g.eligible_delivered.sum()))
print("Power BI values are intentionally blank in the validation template pending dashboard review.")

