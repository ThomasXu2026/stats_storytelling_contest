from math import log10
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "analysis"
GROUPS = ["New visitors", "Returning visitors"]
VISITORS = dict(zip(["New_Visitor", "Returning_Visitor"], GROUPS))
COLORS = ["#087254", "#984624"]
MODEL_NAMES = {
    "M2": "Starting comparison",
    "M3": "More visit details",
    "M4": "More visit details and different treatment of time",
}


def with_visitors(filename, column="visitor"):
    return pd.read_csv(DATA / filename).assign(
        Group=lambda table: table[column].map(VISITORS)
    )


def visitor_colors(legend=None):
    return alt.Color(
        "Group:N", scale=alt.Scale(domain=GROUPS, range=COLORS), legend=legend
    )


def chart(spec, description, height):
    st.altair_chart(
        spec.properties(description=description, height=height)
        .configure_axis(labelColor="#465b51", titleColor="#182820", gridColor="#dbe4d8")
        .configure_view(stroke=None),
        width="stretch",
        theme=None,
    )


def cohort_section(cohorts):
    st.header("The shorter visits had the higher purchase rate")
    st.markdown(
        "Judging the groups by average browsing time alone, returning visitors "
        "would look more promising. They spent **21.49 minutes** on product pages on average, "
        "compared with **10.61 minutes** for new visitors. Yet nearly **one in four** new-visitor "
        "sessions ended in a purchase, versus about **one in seven** returning-visitor sessions. "
        "A shopping session is one visit to the store. A purchase rate of 25% means that about "
        "25 of every 100 visits ended in a purchase. Next, compare longer and shorter visits "
        "within each visitor group."
    )
    measure = st.radio(
        "Compare visitor groups by", ["Purchase rate", "Mean minutes"], horizontal=True
    )
    if measure == "Purchase rate":
        field, label, fmt, maximum = "Rate", "Observed purchase rate", ".0%", 0.30
        cohorts["Value"] = cohorts["Rate"].map("{:.2%}".format)
    else:
        field, label, fmt, maximum = "mean_minutes", "Mean product browsing time (minutes)", ".0f", 30
        cohorts["Value"] = cohorts["mean_minutes"].map("{:.2f} min".format)

    base = alt.Chart(cohorts).encode(
        x=alt.X(f"{field}:Q", title=label, axis=alt.Axis(format=fmt),
                scale=alt.Scale(domain=[0, maximum], nice=False)),
        y=alt.Y("Group:N", title=None, sort=GROUPS),
    )
    bars = base.mark_bar(size=23, cornerRadiusEnd=3).encode(
        color=visitor_colors(),
        tooltip=[alt.Tooltip("Group:N", title="Visitor group"),
                 alt.Tooltip("Value:N", title=measure),
                 alt.Tooltip("sessions:Q", title="Sessions", format=",d"),
                 alt.Tooltip("purchases:Q", title="Purchases", format=",d")],
    )
    labels = base.mark_text(align="left", dx=6, color="#182820").encode(text="Value:N")
    chart(bars + labels, "New and returning visitors compared by " + measure.lower(), 96)
    with st.expander("View exact values"):
        for row in cohorts.itertuples():
            st.write(f"**{row.Group}** — {row.purchases:,} of {row.sessions:,} purchased "
                     f"({row.Rate:.2%}) · mean browsing time {row.mean_minutes:.2f} minutes.")


def duration_section(bands):
    st.header("Within each group, purchase rates generally rose with browsing time")
    st.markdown(
        "Compare the **5 to under 10** and **10 to under 20** minute bands. "
        "Purchase rates rose from **26.4% to 36.3%** for new visitors and from "
        "**12.5% to 17.3%** for returning visitors. These are observed comparisons. "
        "People who browse longer may also open more product pages or arrive through different channels."
    )
    order = bands["band"].unique().tolist()
    selected = st.selectbox("Inspect a product browsing time band", order, index=2)
    bands["Selected"] = bands["band"] == selected
    bars = alt.Chart(bands).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X("band:N", title="Minutes on product pages", sort=order,
                axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Group:N", sort=GROUPS),
        y=alt.Y("Rate:Q", title="Purchase rate", axis=alt.Axis(format="%"),
                scale=alt.Scale(domain=[0, .45], nice=False)),
        color=visitor_colors(alt.Legend(title=None, orient="top")),
        opacity=alt.condition(alt.datum.Selected, alt.value(1), alt.value(.47)),
        tooltip=[alt.Tooltip("Group:N", title="Visitor group"),
                 alt.Tooltip("band:N", title="Minutes"),
                 alt.Tooltip("Rate:Q", title="Observed rate", format=".1%"),
                 alt.Tooltip("purchases:Q", title="Purchases", format=",d"),
                 alt.Tooltip("sessions:Q", title="Sessions", format=",d")],
    )
    chart(bars, "Observed purchase rates in five duration bands by visitor type", 240)
    selected_rows = bands.loc[bands["Selected"]].itertuples()
    st.info(" · ".join(f"**{row.Group}** {row.Rate:.1%} "
                       f"({row.purchases:,} of {row.sessions:,})" for row in selected_rows))
    st.caption("The 40+ minute band contains just 54 new-visitor sessions.")
    with st.expander("View counts for every time band"):
        st.table(
            bands.assign(
                Count=lambda df: df.apply(
                    lambda row: f"{row['purchases']:,} / {row['sessions']:,} ({row['Rate']:.1%})",
                    axis=1,
                )
            ).pivot(index="band", columns="Group", values="Count").reindex(order)
             .rename_axis(index="Minutes", columns=None)
        )


def odds_section(contrasts):
    st.header("Back to the two shoppers")
    st.markdown(
        "Return to the shopper who spent 20 minutes on product pages and the one who spent 10. "
        "Using our latest comparison, imagine both are new visitors and have similar details "
        "included in the analysis, such as how many product pages they viewed. The longer visit "
        "has **36% higher estimated purchase odds**. For two comparable returning visitors, "
        "the estimate is **26% higher**."
    )
    st.markdown(
        "**What this means:** Longer browsing was linked to a higher chance of purchase "
        "in both groups. This comparison did not give us clear evidence that the link "
        "was stronger for new visitors than for returning visitors."
    )
    st.markdown(
        "**What are odds?** If 20 out of 100 visits end in a purchase, there are 20 purchases "
        "for every 80 visits without a purchase. A 36% increase in those odds would take the "
        "purchase rate from 20% to about 25% in this example. The starting rate determines "
        "how much the purchase rate changes."
    )
    name = st.selectbox("Choose a comparison to see its estimates", list(MODEL_NAMES.values()), index=2)
    model = next(code for code, label in MODEL_NAMES.items() if label == name)
    estimates = contrasts.loc[contrasts["Model"] == model]
    axis = alt.Axis(values=[1, 1.2, 1.4, 1.6], format=".1f")
    base = alt.Chart(estimates).encode(
        y=alt.Y("Group:N", title=None, sort=GROUPS), color=visitor_colors()
    )
    scale = alt.Scale(domain=[.95, 1.61], nice=False, zero=False)
    intervals = base.mark_rule(strokeWidth=3).encode(
        x=alt.X("Lower:Q", title="Purchase odds at 20 minutes divided by the odds at 10 minutes", scale=scale, axis=axis),
        x2="Upper:Q",
    )
    points = base.mark_point(filled=True, size=105).encode(
        x=alt.X("OR:Q", scale=scale),
        tooltip=[alt.Tooltip("Group:N", title="Visitor group"),
                 alt.Tooltip("OR:Q", title="Times the odds at 10 minutes", format=".2f"),
                 alt.Tooltip("Lower:Q", title="95% lower bound", format=".2f"),
                 alt.Tooltip("Upper:Q", title="95% upper bound", format=".2f")],
    )
    reference = alt.Chart(pd.DataFrame({"Equal odds": [1]})).mark_rule(
        strokeDash=[4, 4], color="#52675e"
    ).encode(x=alt.X("Equal odds:Q", scale=scale))
    chart(reference + intervals + points, name + ": estimates and uncertainty ranges for the 20-minute comparison", 100)
    for row in estimates.itertuples():
        st.markdown(
            f"**{row.Group}** — {row.OR:.2f} times the purchase odds at 10 minutes "
            f"(uncertainty range: {row.Lower:.2f} to {row.Upper:.2f})."
        )
    st.caption(
        "Each dot is the estimate. Each line shows a range of values reasonably consistent "
        "with the data and the model, called a 95% confidence interval. The dashed line at 1 "
        "marks equal purchase odds at 10 and 20 minutes. Comparing the two groups directly "
        "requires the separate test in the previous section."
    )
    st.info("The latest comparison is provisional and is still being reviewed by our team.")


st.set_page_config(page_title="Does Browsing Longer Mean Buying More?", layout="centered")
cohorts = with_visitors("cohorts.csv").assign(Rate=lambda df: df.purchases / df.sessions)
bands = with_visitors("duration_bands.csv").assign(Rate=lambda df: df.purchases / df.sessions)
contrasts = with_visitors("contrast_table.csv", "Visitor")
sessions = cohorts["sessions"].sum()
purchases = cohorts["purchases"].sum()

st.html(
    f"""
    <style>
      .story-hero {{background:#102e24;color:#f4fae8;padding:clamp(1.2rem,4vw,3rem);
                  border-radius:1rem;margin-bottom:1.2rem}}
      .story-hero h1 {{color:inherit;font:normal clamp(2.55rem,7vw,5rem)/1.02 Georgia,serif;
                      letter-spacing:-.055em;margin:0;padding:0}}
      .story-hero h1 em,.story-hero strong {{color:#ddf4a6}}
      .story-hero p {{max-width:43ch;margin:1rem 0}}
      .story-hero small {{display:block;border-top:1px solid #668877;padding-top:1rem}}
    </style>
    <section class="story-hero">
      <h1>Does browsing longer mean <em>buying more?</em></h1>
      <p>Two shoppers are looking at products in your online store. One spends 10 minutes
      on product pages. The other spends 20. If browsing time were all you could see,
      would you expect the second shopper to be more likely to buy?</p>
      <small>Individual data story based on our statistics course project<br>
      <strong>{sessions:,} sessions</strong> · {purchases:,} purchases ·
      {purchases / sessions:.2%} overall conversion</small>
    </section>
    """
)
cohort_section(cohorts)
st.divider()
duration_section(bands)
st.divider()
st.header("Can the store read the same signal for both groups?")
st.markdown(
    "A store might interpret extra browsing time differently for a first-time visitor than "
    "for someone who has returned. To check, we made three versions of the comparison. "
    "The score in the chart is called a p-value. A smaller value means the pattern we saw "
    "would be harder to explain if browsing time were linked to buying in the same way "
    "for both groups. Scroll to see why the number changed."
)
model_story = (ROOT / "model_story.html").read_text(encoding="utf-8")
interaction_tests = pd.read_csv(DATA / "interaction_tests.csv")
for model, p_value in zip(MODEL_NAMES, interaction_tests["p"], strict=True):
    position = (log10(p_value) + 6) / 6 * 100
    model_story = model_story.replace(f"__{model}_POSITION__", f"{position:.3f}")
st.html(model_story, unsafe_allow_javascript=True)
st.divider()
odds_section(contrasts)
st.divider()
st.header("What can a store infer from the clock?")
st.markdown(
    "In these data, the shopper who browsed for 20 minutes had higher estimated purchase odds "
    "than a comparable shopper who browsed for 10. How much extra browsing time tells us about "
    "new versus returning visitors depends on the model. A shopper may spend longer because "
    "they already intend to buy. The analysis cannot establish that keeping shoppers on product "
    "pages longer would increase sales."
)
with st.expander("Methods, sources & credits"):
    st.markdown(
        """
        Our team excluded 85 sessions labeled “Other” from the original 12,330 and retained
        exact-match rows because unique session IDs were unavailable. The unit is a shopping
        session. Product-page duration is expressed in minutes. A purchase is recorded by
        the binary Revenue field. Descriptive time bands include their lower endpoints.

        To compare visits of different lengths, the analysis holds the other included details
        fixed. In the latest version, we transform minutes using the logarithm of one plus
        minutes. That gives a ten-minute increase early in a visit more weight than a
        ten-minute increase late in a visit. The estimates were similar after we removed
        sessions with especially large influence or records that matched exactly.

        This individual adaptation is based on our team's course project, *From Browsing to Buying*
        by **Haoye Xu, Tien Le, and Yiran Chen**. Our team prepared the data, explored
        the sessions, and fit the initial models. Yiran Chen led diagnostics and model assessment,
        including the proposed revision.

        - [Original data · Online Shoppers Purchasing Intention Dataset, University of California, Irvine](https://doi.org/10.24432/C5F88Q)
        - [Our team's integrated report](https://github.com/tientle/ids-702-final-project/blob/main/final-report.qmd)
        - [Our team's analysis notebook](https://github.com/tientle/ids-702-final-project/blob/main/final_report_analysis.qmd)
        - [Our team's diagnostic outputs](https://github.com/tientle/ids-702-final-project/tree/main/outputs/diagnostics)
        """
    )
