"""An observation atlas with explicit missingness and matched-year sensitivity."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from climate_trends import SOURCE, load, daily, monthly, anomalies, annual, trends

THRESHOLDS = {"80": .8, "95": .95}


def number(x):
    return float(x) if pd.notna(x) else None


def build(path=SOURCE):
    f, audit = load(path)
    d = daily(f)
    countries = audit["countries"]
    years = list(range(int(d.DATE.dt.year.min()), int(d.DATE.dt.year.max())+1))
    base = monthly(d, .8)
    payload = {"countries": countries, "years": years, "audit": audit,
               "source_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
               "coverage": {}, "thresholds": {}, "matched": []}
    for c in countries:
        g = base[base.COUNTRY == c].set_index(["year","month"])
        payload["coverage"][c] = [[number(g.coverage.get((y,m), np.nan))
                                  for m in range(1,13)] for y in years]
    annuals = {}
    for label, fraction in THRESHOLDS.items():
        m = monthly(d, fraction)
        a = anomalies(m)
        y = annual(a)
        annuals[label] = y
        summary = {r["country"]: r for r in trends(y)}
        result = {}
        for c in countries:
            s = y[y.COUNTRY == c].set_index("year")
            g = a[a.COUNTRY == c].set_index(["year","month"])
            result[c] = {"annual": [number(s.anomaly.get(t,np.nan)) for t in years],
                         "monthly": [[number(g.anomaly.get((t,k),np.nan)) for k in range(1,13)] for t in years],
                         "reference_years": [int(g.xs(k,level="month").baseline_years.dropna().iloc[0])
                                             if k in g.index.get_level_values("month") and
                                             len(g.xs(k,level="month").baseline_years.dropna()) else 0
                                             for k in range(1,13)],
                         **summary[c]}
        payload["thresholds"][label] = result
    for c in countries:
        a = annuals["80"].query("COUNTRY == @c")[["year","anomaly"]].dropna()
        b = annuals["95"].query("COUNTRY == @c")[["year","anomaly"]].dropna()
        payload["matched"].append(matched_years(c,a,b))
    return payload


def matched_years(country, a, b):
    """Restrict both anomaly series to exactly the same annual observations."""
    from scipy.stats import theilslopes
    j = a.merge(b,on="year",suffixes=("_80","_95"),validate="one_to_one")
    n = len(j)
    return {"country": country, "n": n,
            "years": j.year.astype(int).tolist(),
            "slope80": float(theilslopes(j.anomaly_80,j.year).slope*10) if n>=10 else None,
            "slope95": float(theilslopes(j.anomaly_95,j.year).slope*10) if n>=10 else None}


def figures(p, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap, BoundaryNorm
    from matplotlib.patches import Patch
    countries, years = p["countries"], p["years"]
    ink, blue, red = "#243441","#365d83","#af4d37"
    with plt.rc_context({"font.family":"DejaVu Sans","font.size":10,"text.color":ink,
                         "axes.labelcolor":ink,"axes.spines.top":False,"axes.spines.right":False,
                         "figure.facecolor":"#faf8f4","axes.facecolor":"#faf8f4"}):
        fig, axes = plt.subplots(len(countries),1,figsize=(11,8),sharex=True,sharey=True)
        fig.subplots_adjust(left=.24,right=.94,top=.79,bottom=.11,hspace=.30)
        fig.text(.05,.95,"AFRICAN CLIMATE RECORDS  /  1980–2023",fontsize=10,weight="bold",color="#6a625a")
        fig.text(.05,.89,"Annual departures from the reference period",fontsize=24,weight="bold")
        fig.text(.05,.845,"1981–2010 monthly reference means · at least 80% daily coverage · all 12 months required",fontsize=10)
        allv=[abs(v) for c in countries for v in p["thresholds"]["80"][c]["annual"] if v is not None]
        limit=max(1,np.ceil(max(allv,default=0)))
        for ax,c in zip(axes,countries):
            g=p["thresholds"]["80"][c]
            v=np.array([np.nan if t is None else t for t in g["annual"]])
            for year,value in zip(years,v):
                if np.isnan(value):ax.axvspan(year-.42,year+.42,color="#e7dfd4",zorder=0)
            ax.axhline(0,color="#a19c94",lw=.8)
            ax.bar(years,v,width=.82,color=[red if x>=0 else blue for x in v])
            ax.set_ylim(-limit,limit);ax.set_xlim(years[0]-.5,years[-1]+.5)
            ax.text(-.10,.50,c,transform=ax.transAxes,ha="right",va="center",weight="bold")
            ax.text(.99,1.02,f'{g["eligible_years"]} eligible years',transform=ax.transAxes,ha="right",fontsize=9,va="bottom")
            if not g["eligible_years"]:ax.text(.50,.4,"No eligible annual anomalies",ha="center",transform=ax.transAxes,color="#71685f")
            ax.grid(axis="y",color="#e2ddd4",lw=.6);ax.set_axisbelow(True)
            for spine in ("left","bottom"):ax.spines[spine].set_visible(False)
            ax.tick_params(length=0,labelsize=9)
        axes[-1].set_xticks(years[::5])
        fig.text(.05,.045,"Recorded temperature anomaly, in unverified source units. Pale columns have no eligible annual anomaly.",fontsize=9)
        fig.savefig(out/"atlas-annual.png",dpi=160);plt.close(fig)
        fig,ax=plt.subplots(figsize=(11,5.2))
        fig.subplots_adjust(left=.16,right=.95,top=.71,bottom=.22)
        fig.text(.05,.94,"RECORD COMPLETENESS",fontsize=10,weight="bold",color="#6a625a")
        fig.text(.05,.86,"Months with sufficient daily observations",fontsize=24,weight="bold")
        fig.text(.05,.80,"Months with at least 80% of days reporting an average temperature.",fontsize=11)
        counts=np.array([[sum(v is not None and v>=.8 for v in row) for row in p["coverage"][c]] for c in countries])
        colors=["#eeeae2","#ded3c3","#b9a48a","#897257","#344b61"]
        ax.imshow(counts,aspect="auto",cmap=ListedColormap(colors),norm=BoundaryNorm([-.5,.5,3.5,7.5,11.5,12.5],5))
        ax.set_yticks(range(len(countries)),countries);ax.set_xticks(range(0,len(years),5),years[::5])
        ax.tick_params(length=0);ax.set_xticks(np.arange(-.5,len(years),1),minor=True);ax.set_yticks(np.arange(-.5,len(countries),1),minor=True)
        ax.grid(which="minor",color="#faf8f4",linewidth=.7);ax.tick_params(which="minor",bottom=False,left=False)
        for spine in ax.spines.values():spine.set_visible(False)
        fig.legend(handles=[Patch(facecolor=c,label=t) for c,t in zip(colors,["0","1–3","4–7","8–11","12"])],loc="lower center",bbox_to_anchor=(.55,.08),ncol=5,frameon=False,title="Eligible months")
        fig.text(.05,.035,"Zero includes years with no recorded days. Reference-period eligibility is assessed separately.",fontsize=9)
        fig.savefig(out/"atlas-coverage.png",dpi=160);plt.close(fig)
        fig,ax=plt.subplots(figsize=(11,5.1))
        fig.subplots_adjust(left=.19,right=.94,top=.71,bottom=.18)
        fig.text(.05,.94,"COVERAGE SENSITIVITY",fontsize=10,weight="bold",color="#6a625a")
        fig.text(.05,.86,"What changes when incomplete years are dropped",fontsize=22,weight="bold")
        fig.text(.05,.80,"Full 80% series compared with the 80% series restricted to years also eligible at 95%.",fontsize=10)
        x=np.arange(len(countries))
        slopes=[]
        for i,r in enumerate(p["matched"]):
            original=p["thresholds"]["80"][r["country"]]["slope_per_decade"]
            restricted=r["slope80"]
            if original is not None:
                slopes.append(original)
                ax.scatter(original,i,facecolor="#faf8f4",edgecolor=blue,s=86,linewidth=1.8,zorder=3)
            if restricted is not None:
                slopes.append(restricted)
                ax.plot([original,restricted],[i,i],color="#9a9083",lw=2,zorder=2)
                ax.scatter(restricted,i,marker="s",color=red,s=40,zorder=4)
                ax.text(max(original,restricted)+.035,i,f'{r["n"]} common yrs',va="center",fontsize=9)
            elif original is not None:
                ax.text(original+.035,i,"No common years",va="center",fontsize=9,color="#71685f")
            else:
                ax.text(.02,i,"No eligible trend",transform=ax.get_yaxis_transform(),va="center",fontsize=10,color="#71685f")
        ax.set_yticks(x,countries);ax.set_ylim(len(countries)-.5,-.5);ax.axvline(0,color="#9a9083",lw=1)
        ax.set_xlim(min(-.15,min(slopes,default=0)-.12),max(.95,max(slopes,default=.8)+.2))
        ax.set_xlabel("Recorded anomaly units per decade");ax.grid(axis="x",color="#e2ddd4");ax.set_axisbelow(True)
        ax.spines["left"].set_visible(False);ax.tick_params(axis="y",length=0)
        from matplotlib.lines import Line2D
        ax.legend(handles=[Line2D([0],[0],marker="o",linestyle="none",markerfacecolor="#faf8f4",markeredgecolor=blue,label="All 80% years"),Line2D([0],[0],marker="s",linestyle="none",markerfacecolor=red,markeredgecolor=red,label="Common years only")],loc="lower right",bbox_to_anchor=(1,1.02),ncol=2,frameon=False)
        fig.text(.05,.045,"At least ten years required for a slope. On common years, changing the monthly reference means adds a constant to annual anomalies.",fontsize=9)
        fig.savefig(out/"atlas-sensitivity.png",dpi=160);plt.close(fig)


def render(payload):
    template = Path(__file__).with_name("atlas.html").read_text()
    return template.replace("__DATA__",json.dumps(payload,ensure_ascii=True,allow_nan=False).replace("<","\\u003c"))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=SOURCE)
    parser.add_argument("--output",type=Path,default=Path("results"))
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    p=build(args.data)
    figures(p,args.output)
    (args.output/"atlas.html").write_text(render(p),encoding="utf-8")
    (args.output/"atlas_metrics.json").write_text(json.dumps(p,allow_nan=False),encoding="utf-8")
    print("MATCHED_TRENDS",json.dumps(p["matched"],allow_nan=False))
