import json

import altair as alt
import pandas as pd
import streamlit as st

COLORS = ["#5B8DEF", "#38B2AC", "#8B93B8", "#C58A5C", "#7A6FD0", "#4C5578"]


def style():
    st.markdown("<style>.block-container {padding-top: 2.5rem; max-width: 1400px;}</style>",
                unsafe_allow_html=True)


@st.cache_data
def load_data():
    with open("trials_clean.json") as file:
        trials = pd.DataFrame(json.load(file))
    with open("trials_extra.json") as file:
        extra = pd.DataFrame.from_dict(json.load(file), orient="index")
    return trials.join(extra, on="id")


def clean(value):
    return str(value).replace("_", " ").capitalize()


def panel(title, series, kind="bar"):
    data = series.rename_axis("name").reset_index(name="count")
    with st.container(border=True):
        st.subheader(title)
        chart = alt.Chart(data)
        if kind == "donut":
            chart = chart.mark_arc(innerRadius=55).encode(
                theta="count:Q", tooltip=["name", "count"],
                color=alt.Color("name:N", title=None, scale=alt.Scale(range=COLORS),
                                legend=alt.Legend(orient="bottom", columns=2)))
        else:
            chart = chart.mark_bar(color=COLORS[0]).encode(
                x=alt.X("count:Q", title="Trials"),
                y=alt.Y("name:N", sort="-x", title=None), tooltip=["name", "count"])
        st.altair_chart(chart.properties(height=270), use_container_width=True)


def overview_page():
    data = load_data()
    st.title("Research overview")
    st.caption("A saved sample of diabetes-related trials from ClinicalTrials.gov, not all trials.")
    countries = data["countries"].explode().dropna()

    k = st.columns(5)
    k[0].metric("Trials", len(data), border=True)
    k[1].metric("Recruiting", int((data.status == "RECRUITING").sum()), border=True)
    k[2].metric("Opening later", int((data.status == "NOT_YET_RECRUITING").sum()), border=True)
    k[3].metric("Countries", countries.nunique(), border=True)
    k[4].metric("Median planned size", f"{data.enrollment.median():.0f}", border=True)

    a, b, c = st.columns([2, 1, 1])
    with a:
        panel("Top countries", countries.value_counts().head(10))
    with b:
        panel("Study type", data.study_type.map(clean).value_counts(), "donut")
    with c:
        panel("Status", data.status.map(clean).value_counts(), "donut")

    d, e, f = st.columns(3)
    with d:
        phases = data.phases.explode().fillna("Not listed").replace("NA", "Not applicable")
        panel("Phases", phases.map(clean).value_counts())
    with e:
        panel("Sponsor type", data.sponsor_type.map(clean).value_counts())
    with f:
        panel("Sex eligibility", data.sex.map(clean).value_counts(), "donut")

    g, h = st.columns(2)
    with g.container(border=True):
        st.subheader("Most active sponsors")
        st.dataframe(data.sponsor.value_counts().head(8), use_container_width=True)
    with h.container(border=True):
        st.subheader("Largest planned studies")
        st.dataframe(data.nlargest(8, "enrollment")[["id", "title", "enrollment"]],
                     hide_index=True, use_container_width=True)


def explore_page():
    data = load_data()
    st.title("Explore trials")
    a, b, c = st.columns([2, 1, 1])
    text = a.text_input("Search titles")
    country = b.multiselect("Country", sorted(data.countries.explode().dropna().unique()))
    kind = c.multiselect("Study type", sorted(data.study_type.unique()), format_func=clean)

    if text:
        data = data[data.title.str.contains(text, case=False, regex=False)]
    if country:
        data = data[data.countries.apply(lambda x: isinstance(x, list) and bool(set(x) & set(country)))]
    if kind:
        data = data[data.study_type.isin(kind)]

    table = data[["id", "title", "status", "study_type", "sponsor", "enrollment"]].copy()
    table["record"] = "https://clinicaltrials.gov/study/" + table.id
    st.caption(f"{len(table)} trials")
    st.dataframe(table, hide_index=True, use_container_width=True, height=520,
                 column_config={"record": st.column_config.LinkColumn("Record", display_text="Open")})
    st.download_button("Download CSV", table.to_csv(index=False), "trials.csv", "text/csv")