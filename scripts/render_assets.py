"""Render publication-ready analytical previews from the committed CSV outputs.

These figures are generated with Python. They are not screenshots of Power BI.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FuncFormatter, PercentFormatter
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NAVY, INK, TEAL, BLUE = "#10243A", "#20364C", "#007F82", "#4777B3"
BG, MUTED, GRID = "#F2F5F9", "#61738A", "#E5EBF1"
COLORS = {"Champions": TEAL, "Loyal": BLUE, "New": "#7AA6B5",
          "Needs Attention": "#E6B24C", "At Risk": "#CB774B", "Lost": "#A65465"}


def style(ax, title, subtitle=""):
    ax.set_facecolor("white")
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=24 if subtitle else 14)
    if subtitle:
        ax.text(0, 1.03, subtitle, transform=ax.transAxes, color=MUTED, fontsize=8.5)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9, length=0, pad=6)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, linewidth=.8)


def canvas(title, subtitle, snapshot):
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    fig.text(.035, .952, "RETAIL INTELLIGENCE", fontsize=10, fontweight="bold", color=TEAL)
    fig.text(.035, .905, title, fontsize=27, fontweight="bold", color=NAVY)
    fig.text(.035, .868, subtitle, fontsize=11, color=MUTED)
    fig.text(.965, .946, "ADITYA SHARMA", fontsize=10, ha="right", color=INK, weight="bold")
    fig.text(.965, .922, f"AS OF {snapshot}", fontsize=9, ha="right", color=MUTED)
    fig.text(.035, .023, "Source: UCI Online Retail II / Chen (2012), CC BY 4.0  •  Positive identified-customer sales in GBP", fontsize=8, color=MUTED)
    fig.text(.965, .023, "Python analytical preview • see powerbi/ for editable report source", fontsize=8, color=MUTED, ha="right")
    return fig


def card(fig, x, label, value, detail, width=.22, y=.70):
    patch = FancyBboxPatch((x,y),width,.12,boxstyle="round,pad=0.009,rounding_size=0.01",
                          transform=fig.transFigure,facecolor="white",edgecolor=GRID,linewidth=.8)
    fig.add_artist(patch)
    fig.text(x+.014,y+.085,label.upper(),fontsize=9,color=MUTED,weight="bold")
    fig.text(x+.014,y+.044,value,fontsize=24,color=NAVY,weight="bold")
    fig.text(x+.014,y+.016,detail,fontsize=8,color=MUTED)


def save(fig, name):
    target = ROOT/"assets"
    target.mkdir(exist_ok=True)
    fig.savefig(target/f"{name}.png",dpi=130,facecolor=fig.get_facecolor())
    plt.close(fig)


def overview(metrics, customers, segments, monthly, history):
    fig=canvas("Customer value & retention", "An auditable view of purchasing behaviour across two years of retail transactions.", metrics["snapshot_date"])
    card(fig,.04,"Positive sales",f"£{metrics['revenue_gbp']/1e6:.2f}M","Excludes returns and missing customer IDs")
    card(fig,.28,"Customers",f"{metrics['customers']:,}","One row per identified purchasing customer")
    card(fig,.52,"Inactive >90 days",f"{metrics['churn_rate']:.2%}",f"{metrics['churned_customers']:,} customers at the snapshot")
    card(fig,.76,"Avg. customer value",f"£{metrics['average_customer_value_gbp']:,.0f}","Observed sales value, not predicted lifetime value")

    ax=fig.add_axes([.105,.39,.365,.22]);style(ax,"Where customer value sits","Share of customers versus share of positive sales")
    y=np.arange(len(segments));ax.barh(y-.17,segments.customer_share*100,.30,color="#BECBD9",label="Customer share")
    ax.barh(y+.17,segments.revenue_share*100,.30,color=[COLORS[s] for s in segments.segment],label="Sales share")
    ax.set_yticks(y,segments.segment);ax.invert_yaxis();ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f"{x:.0f}%"))
    ax.grid(axis="y",visible=False);ax.grid(axis="x",color=GRID);ax.legend(loc="lower right",frameon=False,fontsize=8)

    ax=fig.add_axes([.56,.39,.39,.22]);style(ax,"Sales by month","December 2011 includes only 1–9 December")
    trend=monthly.groupby("year_month").revenue.sum();positions=np.arange(len(trend))
    ax.bar(positions,trend.values/1e6,color=[TEAL]*(len(trend)-1)+["#B9CCD6"],width=.78)
    ax.set_xticks(positions[::4],[x for x in trend.index[::4]],rotation=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f"£{x:.1f}M"))
    ax.annotate("partial",xy=(len(trend)-1,trend.iloc[-1]/1e6),xytext=(len(trend)-2.7,trend.max()/1e6*.8),fontsize=8,color=MUTED,arrowprops={"arrowstyle":"-","color":MUTED})

    ax=fig.add_axes([.07,.105,.40,.17]);style(ax,"Purchasing lifecycle at snapshot", "Active ≤60 days · at risk 61–90 · inactive >90")
    status=customers.lifecycle_status.value_counts().reindex(["Active","At Risk","Churned"],fill_value=0)
    bars=ax.barh(["Active","At risk","Inactive >90d"],status.values,color=[TEAL,"#E6B24C","#A65465"],height=.55)
    ax.invert_yaxis();ax.grid(axis="y",visible=False);ax.grid(axis="x",color=GRID);ax.set_xlim(0,status.max()*1.25)
    for b,v in zip(bars,status):ax.text(v+35,b.get_y()+b.get_height()/2,f"{v:,}  ({v/len(customers):.1%})",va="center",fontsize=9,color=INK)

    ax=fig.add_axes([.56,.105,.39,.17]);style(ax,"Historical inactivity", "Known customers only at each completed month-end; no future data")
    x=np.arange(len(history));ax.plot(x,history.churn_rate,color=BLUE,lw=2.5);ax.fill_between(x,history.churn_rate,color=BLUE,alpha=.08)
    ax.set_xticks(x[::5],history.year_month.iloc[::5]);ax.yaxis.set_major_formatter(PercentFormatter(1));ax.set_ylim(0,max(.6,history.churn_rate.max()*1.15))
    save(fig,"business_overview")


def retention(metrics,customers,sensitivity,cohorts):
    fig=canvas("Retention: decisions & assumptions", "Inactivity is a descriptive signal. Threshold choice changes which customers receive attention.",metrics["snapshot_date"])
    ax=fig.add_axes([.07,.50,.37,.27]);style(ax,"How sensitive is the churn definition?", "Same customer base and snapshot; only the inactivity threshold changes")
    bars=ax.bar(sensitivity.threshold_days.astype(str),sensitivity.churn_rate,color=[TEAL if n==90 else "#A9BCD0" for n in sensitivity.threshold_days],width=.6)
    ax.yaxis.set_major_formatter(PercentFormatter(1));ax.set_ylim(0,1);ax.set_xlabel("Inactivity threshold (days)",color=MUTED,fontsize=9)
    for b,v in zip(bars,sensitivity.churn_rate):ax.text(b.get_x()+b.get_width()/2,v+.025,f"{v:.1%}",ha="center",color=INK,fontsize=10,weight="bold")
    ax=fig.add_axes([.56,.50,.39,.27]);style(ax,"Recency distribution", "Days since last eligible purchase at the fixed historical snapshot")
    ax.hist(customers.recency_days,bins=np.arange(0,761,30),color=BLUE,alpha=.85)
    ax.axvline(90,color="#A65465",lw=1.6,linestyle="--",label=">90-day inactivity cutoff");ax.legend(frameon=False,fontsize=8)
    ax.set_xlabel("Days since last purchase",color=MUTED,fontsize=9);ax.set_ylabel("Customers",color=MUTED,fontsize=9)

    ax=fig.add_axes([.075,.105,.54,.28]);style(ax,"Monthly repeat-purchase activity", "First 12 cohorts and months 0–11; this is activity, not subscription survival")
    pivot=cohorts.pivot(index="cohort_month",columns="period_number",values="retention_rate").iloc[:12,:12]
    cmap=LinearSegmentedColormap.from_list("retention",["#F0F5F7","#B9D9DE",TEAL]);cmap.set_bad(BG)
    ax.imshow(pivot.values,aspect="auto",vmin=0,vmax=1,cmap=cmap)
    ax.set_xticks(range(pivot.shape[1]),[f"M{i}" for i in pivot.columns]);ax.set_yticks(range(pivot.shape[0]),pivot.index)
    ax.grid(False)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v=pivot.iloc[i,j]
            if pd.notna(v):ax.text(j,i,f"{v:.0%}",ha="center",va="center",fontsize=7,color="white" if v>.65 else INK)
    fig.text(.68,.36,"READ THIS CORRECTLY",color=TEAL,fontsize=11,weight="bold")
    notes=["90 days is a business rule, not a verified exit.","Repeat activity can resume after a lapse.","Customers exist only from their first observed sale.","Final partial month is excluded from cohorts.","Retention actions require a controlled experiment."]
    for i,line in enumerate(notes):fig.text(.68,.318-i*.039,line,color=INK,fontsize=9)
    save(fig,"retention_analysis")


def main():
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.unicode_minus":False})
    metrics=json.loads((ROOT/"reports/metrics.json").read_text())
    read=lambda name:pd.read_csv(ROOT/f"data/processed/{name}.csv")
    customers,segments=read("customer_rfm"),read("segment_summary")
    overview(metrics,customers,segments,read("monthly_sales"),read("historical_churn"))
    retention(metrics,customers,read("churn_sensitivity"),read("cohort_retention"))
    print("Rendered assets/business_overview.png and assets/retention_analysis.png from actual outputs.")


if __name__=="__main__":
    main()
