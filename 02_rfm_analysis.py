"""
Syntecxhub Data Analysis Internship - Project 1: Customer Segmentation using RFM Analysis
STEP 2: Calculate RFM, segment customers, analyse behaviour, make charts

Run:  python 02_rfm_analysis.py
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

os.makedirs("charts", exist_ok=True)

# ------------------------------------------------------------------ look & feel
GROUP_COLORS = {"Best customers": "#2F9E44", "Growing": "#4C6EF5", "Needs a nudge": "#FFA94D",
                "High risk": "#F06595", "Lost": "#868E96"}
SEGMENTS = [  # (segment, priority group) - in the order shown in the dashboard
    ("Champions", "Best customers"), ("Loyal", "Best customers"),
    ("Potential Loyalist", "Growing"), ("Promising", "Growing"), ("New Customers", "Growing"),
    ("About To Sleep", "Needs a nudge"), ("Hibernating Customers", "Needs a nudge"), ("Need Attention", "Needs a nudge"),
    ("At Risk", "High risk"), ("Cannot Lose Them", "High risk"), ("Lost Customers", "Lost")]
ORDER = [s for s, _ in SEGMENTS]
GROUP = dict(SEGMENTS)
SEG_COLOR = {s: GROUP_COLORS[g] for s, g in SEGMENTS}
INK, GREY, DARK, BG = "#212529", "#868E96", "#1B1F3B", "#F3F2F1"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.axisbelow": True, "font.size": 11, "axes.titlesize": 14, "axes.titleweight": "bold"})


def save(name):
    plt.tight_layout()
    plt.savefig(f"charts/{name}.png", dpi=150)
    plt.close()


def legend_groups(ax, loc="lower right"):
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=g) for g, c in GROUP_COLORS.items()], frameon=False, loc=loc, fontsize=9)


# ------------------------------------------------------------------ 1. LOAD
sales = pd.read_csv("data/clean_sales.csv", parse_dates=["OrderDate"])
cust = pd.read_csv("data/clean_customers.csv", parse_dates=["BirthDate"])
print("Order lines:", len(sales), "| customers:", len(cust))

# Reference date = the day after the last order in the data, so "recency" is measured
# from the end of the data (the dataset covers 2005-2008, so using today's date would give ~6,000+ days).
REF = sales["OrderDate"].max() + pd.Timedelta(days=1)
print("Reference date:", REF.date())

# ------------------------------------------------------------------ 2. RFM METRICS
rfm = sales.groupby("CustomerKey").agg(
    LastOrder=("OrderDate", "max"),
    Frequency=("SalesOrderNumber", "nunique"),     # distinct orders (an order can have several lines)
    Monetary=("SalesAmount", "sum"),
).reset_index()
rfm["Recency"] = (REF - rfm["LastOrder"]).dt.days   # days since last purchase (lower = better)
rfm["Monetary"] = rfm["Monetary"].round(2)

# ------------------------------------------------------------------ 3. SCORES 1-5 (quintiles, PERCENTILE.INC style)
q = {c: np.percentile(rfm[c], [20, 40, 60, 80]) for c in ["Recency", "Frequency", "Monetary"]}


def score_low_is_best(v, p):      # Recency: smallest days -> 5
    return 5 if v <= p[0] else 4 if v <= p[1] else 3 if v <= p[2] else 2 if v <= p[3] else 1


def score_high_is_best(v, p):     # Frequency / Monetary: largest -> 5
    return 1 if v <= p[0] else 2 if v <= p[1] else 3 if v <= p[2] else 4 if v <= p[3] else 5


rfm["R_Score"] = rfm["Recency"].apply(score_low_is_best, p=q["Recency"])
rfm["F_Score"] = rfm["Frequency"].apply(score_high_is_best, p=q["Frequency"])
rfm["M_Score"] = rfm["Monetary"].apply(score_high_is_best, p=q["Monetary"])
rfm["RFM_Score"] = (rfm["R_Score"].astype(str) + rfm["F_Score"].astype(str) + rfm["M_Score"].astype(str)).astype(int)
print("Percentile cut-offs (20/40/60/80%):", {k: [round(float(x), 1) for x in v] for k, v in q.items()})

# ------------------------------------------------------------------ 4. SEGMENTS (mapping table from Syntecxhub)
mp = pd.read_excel("data/RFM_segment_mapping.xlsx", sheet_name="Sheet1")
ds = pd.read_excel("data/RFM_segment_mapping.xlsx", sheet_name="Sheet2")
title = lambda s: " ".join(w.capitalize() if w.lower() != "to" else "To" for w in s.split())
mp["Segment"] = mp["Segment"].str.strip().apply(title)
ds["Segment"] = ds["Segment"].str.strip().apply(title)
dups = mp[mp["Scores"].duplicated(keep=False)]["Scores"].nunique()
# The supplied table lists 3 scores (231, 241, 251) under two segments; one score must map to ONE segment.
mp = mp.drop_duplicates("Scores", keep="first")[["Scores", "Segment"]]
print(f"Mapping: {len(mp)} unique scores ({dups} scores were listed twice -> kept the first segment)")
rfm = rfm.merge(mp, left_on="RFM_Score", right_on="Scores", how="left").drop(columns="Scores")
assert rfm["Segment"].notna().all(), "some RFM scores have no segment"
rfm["Group"] = rfm["Segment"].map(GROUP)

# ------------------------------------------------------------------ 5. CUSTOMER ATTRIBUTES
c = cust.copy()
c["Age"] = ((REF - c["BirthDate"]).dt.days // 365.25).astype(int)           # age at the end of the data
c["AgeBand"] = pd.cut(c["Age"], [0, 34, 44, 54, 64, 74, 200],
                      labels=["Under 35", "35-44", "45-54", "55-64", "65-74", "75+"])
c["Name"] = c["FirstName"] + " " + c["LastName"]
rfm = rfm.merge(c[["CustomerKey", "Name", "EmailAddress", "Gender", "MaritalStatus", "Age", "AgeBand", "City", "Country",
                   "YearlyIncome"]], on="CustomerKey", how="left")
rfm["AvgOrderValue"] = (rfm["Monetary"] / rfm["Frequency"]).round(2)
rfm["SegmentOrder"] = rfm["Segment"].map({s: i + 1 for i, s in enumerate(ORDER)})
cols = ["CustomerKey", "Name", "EmailAddress", "Gender", "MaritalStatus", "Age", "AgeBand", "City", "Country", "YearlyIncome",
        "LastOrder", "Recency", "Frequency", "Monetary", "AvgOrderValue", "R_Score", "F_Score", "M_Score", "RFM_Score",
        "Segment", "Group", "SegmentOrder"]
rfm = rfm[cols].sort_values(["SegmentOrder", "Monetary"], ascending=[True, False])
rfm.to_csv("data/rfm_customers.csv", index=False)

# ------------------------------------------------------------------ 6. SEGMENT SUMMARY
n, total = len(rfm), rfm["Monetary"].sum()
seg = rfm.groupby("Segment").agg(
    Customers=("CustomerKey", "count"), Sales=("Monetary", "sum"),
    AvgRecency=("Recency", "mean"), AvgFrequency=("Frequency", "mean"), AvgMonetary=("Monetary", "mean"),
    AvgOrderValue=("AvgOrderValue", "mean"), PctFemale=("Gender", lambda s: (s == "Female").mean() * 100),
    PctMarried=("MaritalStatus", lambda s: (s == "Married").mean() * 100),
    AvgAge=("Age", "mean"), AvgIncome=("YearlyIncome", "mean"),
    TopCountry=("Country", lambda s: s.value_counts().index[0]),
).reindex(ORDER)
seg["PctCustomers"] = seg["Customers"] / n * 100
seg["PctSales"] = seg["Sales"] / total * 100
seg["Group"] = [GROUP[s] for s in seg.index]
seg = seg.merge(ds, left_index=True, right_on="Segment", how="left").set_index("Segment").reindex(ORDER)
seg.round(2).to_csv("data/rfm_segment_summary.csv")
pd.set_option("display.width", 250, "display.max_columns", 30)
print("\n", seg[["Customers", "PctCustomers", "Sales", "PctSales", "AvgRecency", "AvgFrequency", "AvgMonetary"]].round(1).to_string())

# product behaviour: top product per segment by sales
sp = sales.merge(rfm[["CustomerKey", "Segment"]], on="CustomerKey")
top_prod = sp.groupby(["Segment", "ProductName"])["SalesAmount"].sum().reset_index()
top_prod = top_prod.sort_values("SalesAmount", ascending=False).groupby("Segment").head(1).set_index("Segment")["ProductName"]
seg["TopProduct"] = top_prod.reindex(ORDER)

# ------------------------------------------------------------------ 7. CHARTS
y = np.arange(len(ORDER))[::-1]


def hbar(ax, values, fmt, title_, xlabel=None):
    b = ax.barh(y, values.values, color=[SEG_COLOR[s] for s in ORDER], height=0.65)
    ax.set_yticks(y); ax.set_yticklabels(ORDER)
    for yy, v in zip(y, values.values):
        ax.text(v, yy, " " + fmt(v), va="center", fontsize=9.5)
    ax.set_title(title_); ax.set_xlim(0, values.max() * 1.18)
    if xlabel: ax.set_xlabel(xlabel)
    ax.grid(axis="y", visible=False)


# 1 customers by segment
fig, ax = plt.subplots(figsize=(9, 6)); hbar(ax, seg["Customers"], lambda v: f"{v:,.0f}", "Number of Customers by Segment")
legend_groups(ax); save("1_customers_by_segment")

# 2 sales by segment
fig, ax = plt.subplots(figsize=(9, 6)); hbar(ax, seg["Sales"], lambda v: f"${v / 1e6:.2f}M", "Total Sales by Segment")
legend_groups(ax); save("2_sales_by_segment")

# 3 R, F, M by segment (3 panels)
fig, axes = plt.subplots(1, 3, figsize=(16, 6), sharey=True)
for ax, col, t, f in zip(axes, ["AvgRecency", "AvgFrequency", "AvgMonetary"],
                         ["Avg Recency (days since last order)", "Avg Frequency (orders)", "Avg Monetary ($ spent)"],
                         [lambda v: f"{v:,.0f}", lambda v: f"{v:.1f}", lambda v: f"${v:,.0f}"]):
    hbar(ax, seg[col], f, t); ax.title.set_fontsize(12)
axes[1].set_yticklabels([]); axes[2].set_yticklabels([])
save("3_rfm_values_by_segment")

# 4 % customers vs % sales
fig, ax = plt.subplots(figsize=(10, 6))
h = 0.38
ax.barh(y + h / 2, seg["PctCustomers"], h, color="#4C6EF5", label="% of customers")
ax.barh(y - h / 2, seg["PctSales"], h, color="#FFA94D", label="% of sales")
for yy, a, b in zip(y, seg["PctCustomers"], seg["PctSales"]):
    ax.text(a, yy + h / 2, f" {a:.1f}%", va="center", fontsize=9); ax.text(b, yy - h / 2, f" {b:.1f}%", va="center", fontsize=9)
ax.set_yticks(y); ax.set_yticklabels(ORDER); ax.set_xlabel("% of total"); ax.grid(axis="y", visible=False)
ax.set_title("Share of Customers vs Share of Sales"); ax.legend(frameon=False, loc="lower right")
save("4_customers_vs_sales_share")

# 5 R x F heatmap (customers)
hm = rfm.pivot_table(index="R_Score", columns="F_Score", values="CustomerKey", aggfunc="count").reindex(index=range(1, 6), columns=range(1, 6)).fillna(0).astype(int).sort_index(ascending=False)
fig, ax = plt.subplots(figsize=(7.5, 6)); im = ax.imshow(hm.values, cmap="Blues")
ax.set_xticks(range(5)); ax.set_xticklabels(hm.columns); ax.set_yticks(range(5)); ax.set_yticklabels(hm.index)
for i in range(5):
    for j in range(5):
        ax.text(j, i, f"{hm.values[i, j]:,}", ha="center", va="center", color="white" if hm.values[i, j] > hm.values.max() / 2 else INK)
ax.set_xlabel("Frequency score (5 = most orders)"); ax.set_ylabel("Recency score (5 = most recent)")
ax.set_title("Customers by Recency and Frequency Score"); ax.grid(False)
save("5_recency_frequency_heatmap")

# 6 demographics of segments: gender & age band (100% stacked)
fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=True)
g = rfm.pivot_table(index="Segment", columns="Gender", values="CustomerKey", aggfunc="count").reindex(ORDER)
g = g.div(g.sum(axis=1), axis=0) * 100
axes[0].barh(y, g["Female"], color="#F06595", label="Female"); axes[0].barh(y, g["Male"], left=g["Female"], color="#4C6EF5", label="Male")
axes[0].set_yticks(y); axes[0].set_yticklabels(ORDER); axes[0].set_title("Gender mix by Segment (%)"); axes[0].legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.07))
a = rfm.pivot_table(index="Segment", columns="AgeBand", values="CustomerKey", aggfunc="count", observed=False).reindex(ORDER)
a = a.div(a.sum(axis=1), axis=0) * 100
left = np.zeros(len(ORDER))
for col_, color in zip(a.columns, ["#E7F5FF", "#A5D8FF", "#4DABF7", "#228BE6", "#1864AB", "#0B2E59"]):
    axes[1].barh(y, a[col_].values, left=left, color=color, label=col_); left += a[col_].values
axes[1].set_title("Age band mix by Segment (%)"); axes[1].legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.07), fontsize=9)
for ax in axes: ax.grid(axis="y", visible=False); ax.set_xlim(0, 100)
save("6_gender_age_by_segment")

# 7 country by segment (sales)
cs = rfm.pivot_table(index="Segment", columns="Country", values="Monetary", aggfunc="sum").reindex(ORDER).fillna(0) / 1e6
fig, ax = plt.subplots(figsize=(11, 6)); left = np.zeros(len(ORDER))
for col_, color in zip(cs.columns, ["#4C6EF5", "#F06595", "#FFA94D", "#2F9E44", "#845EF7", "#868E96"]):
    ax.barh(y, cs[col_].values, left=left, color=color, label=col_); left += cs[col_].values
ax.set_yticks(y); ax.set_yticklabels(ORDER); ax.set_xlabel("Sales ($ millions)"); ax.set_title("Sales by Segment and Country")
ax.legend(frameon=False, loc="lower right"); ax.grid(axis="y", visible=False)
save("7_country_by_segment")

# 8 Pareto: customers ranked by spend
srt = rfm.sort_values("Monetary", ascending=False)
cum_c = np.arange(1, n + 1) / n * 100; cum_s = srt["Monetary"].cumsum() / total * 100
top20 = float(cum_s.iloc[int(n * 0.2) - 1]); top10 = float(cum_s.iloc[int(n * 0.1) - 1])
fig, ax = plt.subplots(figsize=(8, 6)); ax.plot(cum_c, cum_s.values, color="#4C6EF5", linewidth=3)
ax.plot([0, 100], [0, 100], color=GREY, linestyle="--", linewidth=1)
ax.scatter([20], [top20], color="#F06595", zorder=5, s=70); ax.annotate(f"Top 20% of customers\n= {top20:.0f}% of sales", (20, top20), textcoords="offset points", xytext=(15, -35), fontsize=11)
ax.set_xlabel("% of customers (highest spenders first)"); ax.set_ylabel("% of total sales"); ax.set_title("A Few Customers Drive Most Sales")
save("8_pareto_sales_concentration")

# ------------------------------------------------------------------ 8. DASHBOARD IMAGE (Python-generated overview)
fig = plt.figure(figsize=(16, 9), dpi=120, facecolor=BG)
bg = fig.add_axes([0, 0, 1, 1]); bg.set_xlim(0, 1); bg.set_ylim(0, 1); bg.axis("off")


def card(x, y_, w, h, c="white"):
    bg.add_patch(FancyBboxPatch((x, y_), w, h, boxstyle="round,pad=0,rounding_size=0.006", fc=c, ec="#DEE2E6", lw=1))


bg.add_patch(Rectangle((0, 0.925), 1, 0.075, fc=DARK, ec="none"))
bg.text(0.014, 0.962, "Customer Segmentation (RFM Analysis) Dashboard", color="white", fontsize=19, fontweight="bold", va="center")
bg.text(0.986, 0.962, "Generated with Python  |  Adventure Works customers", color="#ADB5BD", fontsize=10, ha="right", va="center")
kp = [("Total Customers", f"{n:,}", "#4C6EF5"), ("Total Sales", f"${total / 1e6:.2f}M", "#2F9E44"),
      ("Avg Orders / Customer", f"{rfm['Frequency'].mean():.2f}", "#845EF7"),
      ("Champions + Loyal", f"{seg.loc[['Champions', 'Loyal'], 'PctSales'].sum():.0f}% of sales", "#F06595")]
kw = (0.98 - 0.02 - 3 * 0.01) / 4
for i, (t, v, col_) in enumerate(kp):
    x = 0.01 + i * (kw + 0.01); card(x, 0.80, kw, 0.105); bg.add_patch(Rectangle((x, 0.80), 0.005, 0.105, fc=col_, ec="none"))
    bg.text(x + 0.018, 0.88, t, fontsize=11, color=GREY, va="center"); bg.text(x + 0.018, 0.832, v, fontsize=25, fontweight="bold", color=INK, va="center")
cw = (0.98 - 0.02) / 3
pos = [(0.01 + i * (cw + 0.0), 0.405) for i in range(2)] + [(0.01 + 2 * cw, 0.405)] + [(0.01, 0.03), (0.01 + cw, 0.03), (0.01 + 2 * cw, 0.03)]
for (px, py) in pos: card(px + 0.004, py, cw - 0.008, 0.36)


def ax_at(i, ttl, ypad=0.065):
    px, py = pos[i]; a = fig.add_axes([px + 0.105, py + ypad, cw - 0.135, 0.36 - ypad - 0.07])
    fig.text(px + 0.016, py + 0.325, ttl, fontsize=11.5, fontweight="bold", color=INK); return a


def mini(ax, vals, fmt, xl=None):
    ax.barh(y, vals.values, color=[SEG_COLOR[s] for s in ORDER], height=0.65); ax.set_yticks(y); ax.set_yticklabels(ORDER, fontsize=8.5)
    for yy, v in zip(y, vals.values): ax.text(v, yy, " " + fmt(v), va="center", fontsize=8)
    ax.set_xlim(0, vals.max() * 1.25); ax.grid(axis="y", visible=False); ax.tick_params(axis="x", labelsize=8)


mini(ax_at(0, "Customers by Segment"), seg["Customers"], lambda v: f"{v:,.0f}")
mini(ax_at(1, "Total Sales by Segment"), seg["Sales"], lambda v: f"${v / 1e6:.1f}M")
mini(ax_at(2, "Avg Recency (days since last order)"), seg["AvgRecency"], lambda v: f"{v:,.0f}")
mini(ax_at(3, "Avg Frequency (orders)"), seg["AvgFrequency"], lambda v: f"{v:.1f}")
mini(ax_at(4, "Avg Monetary ($ spent)"), seg["AvgMonetary"], lambda v: f"${v:,.0f}")
px, py = pos[5]; fig.text(px + 0.016, py + 0.325, "Key Insights", fontsize=11.5, fontweight="bold", color=INK)
risk_sales = seg.loc[["At Risk", "Cannot Lose Them"], "PctSales"].sum(); risk_cust = seg.loc[["At Risk", "Cannot Lose Them"], "Customers"].sum()
ins = [("1", "Few customers, most sales", f"Top 20% of customers = {top20:.0f}% of sales"),
       ("2", "Protect the best", f"Champions: {seg.loc['Champions', 'PctCustomers']:.0f}% of customers, {seg.loc['Champions', 'PctSales']:.0f}% of sales"),
       ("3", "Win back high-value risk", f"{risk_cust:,} At Risk / Cannot Lose customers = {risk_sales:.0f}% of sales"),
       ("4", "Grow new buyers", f"{seg.loc['New Customers', 'Customers']:,} new customers, only {seg.loc['New Customers', 'PctSales']:.1f}% of sales")]
yy = py + 0.27
for k, hd, body in ins:
    bg.add_patch(FancyBboxPatch((px + 0.016, yy - 0.012), 0.016, 0.04, boxstyle="round,pad=0,rounding_size=0.003", fc="#4C6EF5", ec="none"))
    bg.text(px + 0.024, yy + 0.008, k, color="white", fontsize=10, fontweight="bold", ha="center", va="center")
    bg.text(px + 0.04, yy + 0.016, hd, fontsize=10.5, fontweight="bold", color=INK, va="center"); bg.text(px + 0.04, yy - 0.008, body, fontsize=9, color=GREY, va="center")
    yy -= 0.062
from matplotlib.patches import Patch
fig.legend(handles=[Patch(color=c_, label=g_) for g_, c_ in GROUP_COLORS.items()], loc="lower center", ncol=5, frameon=False, fontsize=9, bbox_to_anchor=(0.5, -0.005))
fig.savefig("charts/0_rfm_dashboard_overview.png", dpi=120, facecolor=BG); plt.close(fig)

# ------------------------------------------------------------------ 9. STATS FOR THE README
stats = {
    "customers": n, "sales_total": round(float(total), 2), "orders": int(sales["SalesOrderNumber"].nunique()), "lines": len(sales),
    "date_from": str(sales["OrderDate"].min().date()), "date_to": str(sales["OrderDate"].max().date()), "ref_date": str(REF.date()),
    "cutoffs": {k: [round(float(x), 2) for x in v] for k, v in q.items()}, "dup_scores": int(dups),
    "freq_counts": rfm["Frequency"].value_counts().sort_index().to_dict(), "top20": round(top20, 1), "top10": round(top10, 1),
    "one_time_pct": round(float((rfm["Frequency"] == 1).mean() * 100), 1),
    "segments": {s: {k: (round(float(v), 2) if isinstance(v, (int, float, np.floating, np.integer)) else str(v))
                     for k, v in seg.loc[s, ["Customers", "PctCustomers", "Sales", "PctSales", "AvgRecency", "AvgFrequency", "AvgMonetary",
                                             "AvgOrderValue", "PctFemale", "PctMarried", "AvgAge", "TopCountry", "TopProduct", "Description",
                                             "Marketing Action"]].items()} for s in ORDER},
    "country_sales": (rfm.groupby("Country")["Monetary"].sum() / total * 100).round(1).to_dict(),
    "gender_sales": (rfm.groupby("Gender")["Monetary"].sum() / total * 100).round(1).to_dict(),
}
json.dump(stats, open("data/summary_stats.json", "w"), indent=2)
print("\nTop 10% of customers =", stats["top10"], "% of sales | top 20% =", stats["top20"], "% | one-time buyers:", stats["one_time_pct"], "%")
print("Done. Outputs: data/rfm_customers.csv, data/rfm_segment_summary.csv, charts/*.png")
