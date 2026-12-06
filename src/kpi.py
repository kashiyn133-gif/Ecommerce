import pandas as pd
DATE_COLUMNS = ["order_purchase_timestamp","order_approved_at","order_delivered_carrier_date","order_delivered_customer_date","order_estimated_delivery_date"]
def prepare_order_metrics(orders):
    df=orders.copy()
    for col in DATE_COLUMNS:
        if col in df: df[col]=pd.to_datetime(df[col],errors="coerce")
    df["order_status"]=df["order_status"].astype("string").str.strip().str.lower()
    actual,promised=df["order_delivered_customer_date"],df["order_estimated_delivery_date"]
    delivered=df["order_status"].eq("delivered")
    df["delay_days"]=(actual.dt.normalize()-promised.dt.normalize()).dt.days
    df["eligible_delivered"]=delivered & actual.notna() & promised.notna()
    df["on_time"]=df["eligible_delivered"] & df["delay_days"].le(0)
    df["late"]=df["eligible_delivered"] & df["delay_days"].gt(0)
    df["canceled"]=df["order_status"].eq("canceled")
    df["unavailable"]=df["order_status"].eq("unavailable")
    purchase,carrier=df["order_purchase_timestamp"],df["order_delivered_carrier_date"]
    df["delivery_days"]=(actual-purchase).dt.total_seconds()/86400
    df["processing_days"]=(carrier-purchase).dt.total_seconds()/86400
    df["transit_days"]=(actual-carrier).dt.total_seconds()/86400
    df["delay_for_kpi"]=df["delay_days"].where(df["eligible_delivered"])
    df["processing_for_kpi"]=df["processing_days"].where(delivered & carrier.notna())
    df["transit_for_kpi"]=df["transit_days"].where(delivered & carrier.notna() & actual.notna())
    return df
def headline_kpis(df):
    n=len(df); eligible=int(df["eligible_delivered"].sum()); on_time=int(df["on_time"].sum()); canceled=int(df["canceled"].sum())
    delay=df.loc[df["eligible_delivered"],"delay_days"].mean()
    duration=df.loc[df["eligible_delivered"],"delivery_days"].mean()
    return pd.DataFrame([
        ("On-time delivery rate (%)",on_time,eligible,on_time/eligible*100),
        ("Cancellation rate (%)",canceled,n,canceled/n*100),
        ("Average delay (calendar days; actual minus promised)",delay,eligible,delay),
        ("Average delivery duration (elapsed days)",duration,eligible,duration),
    ],columns=["kpi","numerator_or_value","denominator","value"])
