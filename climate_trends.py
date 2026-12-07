"""Explore historical temperature observations without assuming station coverage or units."""
from pathlib import Path
import calendar,hashlib,json
import numpy as np,pandas as pd
from scipy.stats import theilslopes
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/"Africa_climate_change.csv"
TEMPS=["TAVG","TMAX","TMIN"]

def load(path=SOURCE):
    raw=pd.read_csv(path)
    if not set(["COUNTRY","DATE",*TEMPS]).issubset(raw):raise ValueError("Missing columns")
    f=raw[["COUNTRY","DATE",*TEMPS]].copy()
    f["COUNTRY"]=f.COUNTRY.astype("string").str.strip()
    if f.COUNTRY.isna().any() or f.COUNTRY.eq("").any():raise ValueError("Invalid country labels")
    f["DATE"]=pd.to_datetime(f.DATE,format="%Y%m%d %H%M%S",errors="raise").dt.normalize()
    for col in TEMPS:f[col]=pd.to_numeric(f[col],errors="raise")
    if np.isinf(f[TEMPS].to_numpy()).any():raise ValueError("Infinite measurements")
    order=f.TMIN.notna()&f.TMAX.notna()&f.TMIN.gt(f.TMAX)
    between=f.TAVG.notna()&((f.TMIN.notna()&f.TAVG.lt(f.TMIN))|(f.TMAX.notna()&f.TAVG.gt(f.TMAX)))
    # Do not discard otherwise valid measurements from a row. The average field
    # is excluded from the primary analysis only when inconsistent with a reported bound.
    f.loc[between|order,"TAVG"]=np.nan
    q={"rows":len(raw),"countries":sorted(f.COUNTRY.unique().tolist()),"start":str(f.DATE.min().date()),"end":str(f.DATE.max().date()),
       "missing_source":{c:int(raw[c].isna().sum()) for c in TEMPS},"inverted_min_max_rows":int(order.sum()),"average_outside_bounds_rows":int(between.sum()),
       "identical_selected_rows":int(f.duplicated().sum()),"temperature_units":"Unverified source units"}
    return f,q

def daily(f):
    # Multiple rows may represent different sites; no station ID is available.
    # Identical records are not deduplicated because their identity is unknown.
    return f.groupby(["COUNTRY","DATE"],observed=True).agg(avg=("TAVG","mean"),valid_readings=("TAVG","count"),source_rows=("TAVG","size")).reset_index()

def monthly(d,min_fraction=.8):
    if not 0<min_fraction<=1:raise ValueError("Invalid coverage threshold")
    f=d.copy();f["year"]=f.DATE.dt.year;f["month"]=f.DATE.dt.month
    m=f.groupby(["COUNTRY","year","month"],observed=True).agg(mean=("avg","mean"),days=("avg","count"),readings=("valid_readings","sum")).reset_index()
    m["calendar_days"]=[calendar.monthrange(int(y),int(mo))[1] for y,mo in zip(m.year,m.month)]
    m["coverage"]=m.days/m.calendar_days
    m.loc[m.coverage<min_fraction,"mean"]=np.nan
    return m

def anomalies(m,baseline=(1981,2010),min_baseline_years=15):
    ref=m.loc[m.year.between(*baseline)].groupby(["COUNTRY","month"],observed=True)["mean"].agg(baseline_mean="mean",baseline_years="count").reset_index()
    ref.loc[ref.baseline_years<min_baseline_years,"baseline_mean"]=np.nan
    out=m.merge(ref,on=["COUNTRY","month"],how="left",validate="many_to_one")
    out["anomaly"]=out["mean"]-out.baseline_mean
    return out

def annual(a,min_months=12):
    # All calendar months are required in the primary annual comparison.
    out=a.groupby(["COUNTRY","year"],observed=True).agg(anomaly=("anomaly","mean"),months=("anomaly","count"),readings=("readings","sum")).reset_index()
    out.loc[out.months<min_months,"anomaly"]=np.nan
    return out

def trends(annual_frame):
    rows=[]
    for country,g in annual_frame.groupby("COUNTRY",observed=True):
        v=g.dropna(subset=["anomaly"])
        row={"country":str(country),"eligible_years":len(v),"first_year":int(v.year.min()) if len(v) else None,"last_year":int(v.year.max()) if len(v) else None,"slope_per_decade":None}
        if len(v)>=10:
            row["slope_per_decade"]=float(theilslopes(v.anomaly,v.year).slope*10)
        rows.append(row)
    return rows

def run(path=SOURCE,out=ROOT/"results"):
    f,q=load(path);d=daily(f);m=monthly(d);a=anomalies(m);y=annual(a)
    out.mkdir(parents=True,exist_ok=True)
    m.to_csv(out/"monthly_coverage.csv",index=False);a.to_csv(out/"monthly_anomalies.csv",index=False);y.to_csv(out/"annual_anomalies.csv",index=False)
    primary=trends(y);strict=trends(annual(anomalies(monthly(d,.95))))
    report={"data":q,"source_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"country_days":len(d),"country_days_multiple_rows":int(d.source_rows.gt(1).sum()),
            "monthly_observations":len(m),"eligible_months":int(m["mean"].notna().sum()),"primary_trends":primary,"strict_95_percent_coverage_trends":strict}
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"font.size":10,"figure.facecolor":"#faf8f4","axes.facecolor":"#faf8f4","axes.prop_cycle":plt.cycler(color=["#365d83","#af4d37","#897257","#253443","#8e7795"])})
    fig,ax=plt.subplots(figsize=(10,5),constrained_layout=True)
    for name,g in y.groupby("COUNTRY",observed=True):
        v=g.set_index("year").anomaly.reindex(range(int(y.year.min()),int(y.year.max())+1))
        if v.notna().any():ax.plot(v.index,v,marker=".",label=name,linewidth=1.2)
    ax.axhline(0,color="#777",lw=1);ax.set(title="Annual temperature anomalies relative to 1981–2010",xlabel="Year",ylabel="Anomaly (source units)");ax.legend(ncol=2)
    fig.savefig(out/"annual_anomalies.png",dpi=160);plt.close(fig)
    coverage=m.groupby(["COUNTRY","year"],observed=True)["mean"].count().unstack("year").reindex(columns=range(int(y.year.min()),int(y.year.max())+1)).fillna(0)
    fig,ax=plt.subplots(figsize=(12,4.5),constrained_layout=True);im=ax.imshow(coverage.to_numpy(),aspect="auto",vmin=0,vmax=12,cmap="cividis")
    ax.set_yticks(range(len(coverage)),coverage.index);ticks=list(range(0,len(coverage.columns),5));ax.set_xticks(ticks,[str(coverage.columns[i]) for i in ticks]);fig.colorbar(im,ax=ax,label="Eligible months (0–12)");ax.set(title="Monthly temperature coverage by country and year",xlabel="Year")
    fig.savefig(out/"coverage.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4.5),constrained_layout=True)
    eligible=[r for r in primary if r["slope_per_decade"] is not None]
    if eligible:
        ax.barh([r["country"] for r in eligible],[r["slope_per_decade"] for r in eligible],color="#365d83")
    else:ax.text(.5,.5,"No eligible trends",ha="center",transform=ax.transAxes)
    ax.axvline(0,color="#777",lw=1);ax.set(title="Descriptive Theil–Sen slopes",xlabel="Recorded temperature anomaly units per decade")
    fig.savefig(out/"trend_slopes.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,5),constrained_layout=True)
    names=[r["country"] for r in primary]
    x=np.arange(len(names));a_counts=[r["eligible_years"] for r in primary];b_counts=[r["eligible_years"] for r in strict]
    ax.bar(x-.18,a_counts,.36,label="80% daily coverage",color="#365d83");ax.bar(x+.18,b_counts,.36,label="95% daily coverage",color="#cdbda6")
    ax.set_xticks(x,names);ax.set(title="Sensitivity of eligible annual anomalies to monthly coverage",ylabel="Years with all 12 eligible anomalies");ax.legend()
    fig.savefig(out/"coverage_sensitivity.png",dpi=160);plt.close(fig)
    print(json.dumps(report,indent=2,allow_nan=False))
    return report
if __name__=="__main__":run()
