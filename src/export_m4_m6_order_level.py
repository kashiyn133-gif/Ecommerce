from pathlib import Path
import pandas as pd
from m4_m6_metrics import prepare_order_metrics
ROOT=Path(__file__).resolve().parents[1]
RAW,INTERIM,OUT=ROOT/"data/raw",ROOT/"data/interim",ROOT/"data/processed/m4_m6_order_level.csv"
orders=prepare_order_metrics(pd.read_csv(INTERIM/"orders_clean.csv",low_memory=False))
items=pd.read_csv(RAW/"olist_order_items_dataset.csv",usecols=["order_id","product_id"])
products=pd.read_csv(RAW/"olist_products_dataset.csv",usecols=["product_id","product_category_name"])
translation=pd.read_csv(RAW/"product_category_name_translation.csv")
items=items.merge(products,on="product_id",how="left").merge(translation,on="product_category_name",how="left")
items["category"]=items["product_category_name_english"].fillna(items["product_category_name"]).fillna("Unknown category")
per_order=items.groupby("order_id")["category"].agg(lambda s: sorted(set(s))[0] if len(set(s))==1 else "Mixed categories")
orders["category_segment"]=orders["order_id"].map(per_order).fillna("No order item")
orders.to_csv(OUT,index=False)
print("Saved data/processed/m4_m6_order_level.csv")
print("Rows:",len(orders),"unique orders:",orders.order_id.nunique(),"category labels:",orders.category_segment.nunique())
