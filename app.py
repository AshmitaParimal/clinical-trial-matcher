import html
import json
from datetime import datetime
from pathlib import Path

import altair as alt
import chromadb
import pandas as pd
import streamlit as st
import requests
import time
from google.genai import errors
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sentence_transformers import SentenceTransformer
from filters import passes_filters

APP = "MedQuest Trials"
COLORS = ["#8E1B5C", "#2F6690", "#2A9D8F", "#E09F3E", "#C2548F", "#6D597A"]
PROFILE = Path("profile.json")
load_dotenv()
st.set_page_config(page_title=APP, layout="wide")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600;700&family=Inter:wght@400;500;700&family=IBM+Plex+Mono:wght@500&display=swap');
.stApp p, .stApp label, .stApp input, .stApp button {font-family:'Inter',sans-serif;}
h1,h2,h3 {font-family:'Source Serif 4',serif !important; color:#5C0F3B;}
h1 {font-size:1.9rem !important;} h3 {font-size:1.1rem !important;}
.block-container {padding-top:3rem; max-width:1400px;}
.hero {background:linear-gradient(120deg,#4A0D30,#8E1B5C); border-radius:10px; padding:22px 28px; margin-bottom:16px;}
.hero b {display:block; color:#FFF; font:700 1.7rem 'Source Serif 4',serif;}
.hero span {color:#F9DCEB;}
.kpi {background:#FFF; border:1px solid #EBDDE4; border-radius:8px; padding:12px 14px; margin-bottom:12px;}
.kpi strong {display:block; font:700 1.6rem 'Inter'; text-align:right; padding:0 8px; border-radius:5px;}
.kpi b {color:#2B1B25;} .kpi small {display:block; color:#806A76;}
.tag {display:inline-block; padding:2px 10px; border-radius:4px; margin:0 6px 4px 0; font-size:.78rem; font-weight:700;}
.dark {background:#6B1747; color:#FFF;} .light {background:#F7E1ED; color:#6B1747;} .live {background:#E0F2EC; color:#146C5A;}
.nct {font-family:'IBM Plex Mono'; color:#2F6690;}
[data-testid="stExpander"] summary {background:#F7E1ED;}
[data-testid="stExpander"] summary p {font-weight:400; font-size:0.95rem; color:#5C0F3B;}
</style>""", unsafe_allow_html=True)


def read(path):
    with open(path) as file:
        return json.load(file)


@st.cache_resource
def load():
    extra = read("trials_extra.json")
    trials = {t["id"]: {**t, **extra.get(t["id"], {})} for t in read("trials_clean.json")}
    model = SentenceTransformer("all-MiniLM-L6-v2")
    collection = chromadb.PersistentClient(path="chroma_db").get_collection("trials")
    return trials, model, collection


trials, model, collection = load()
data = pd.DataFrame(trials.values())
if "profile" not in st.session_state:
    st.session_state.profile = read(PROFILE) if PROFILE.exists() else {"name": "", "role": "Student researcher", "saved": []}
profile = st.session_state.profile
if "contact_cache" not in st.session_state:
    st.session_state.contact_cache = {}


def store():
    PROFILE.write_text(json.dumps(profile))


def nice(value):
    return str(value).replace("_", " ").capitalize()


def hero(title, text):
    st.markdown(f'<div class="hero"><b>{html.escape(title)}</b><span>{html.escape(text)}</span></div>', unsafe_allow_html=True)


def kpis(items):
    for column, color, (title, value, hint) in zip(st.columns(len(items)), COLORS, items):
        column.markdown(f'<div class="kpi"><strong style="color:{color};background:{color}14">{value}</strong><b>{title}</b><small>{hint}</small></div>', unsafe_allow_html=True)


def match_label(score):
    if score >= 0.6:
        return "Very close topic"
    if score >= 0.5:
        return "Close topic"
    return "Some overlap"


def printable(t, questions, notes):
    e = html.escape
    asks = "".join(f"<li>{e(q)}</li>" for q in questions)
    return (f'<meta charset="utf-8"><body style="font-family:sans-serif;max-width:760px;margin:auto">'
            f'<h1>{e(t["title"])}</h1><p>{t["id"]} | {nice(t["status"])} | saved copy</p>'
            f'<h2>Questions to ask</h2><ul>{asks}</ul><h2>My notes</h2><p>{e(notes)}</p>'
            f'<h2>Summary</h2><p>{e(t["summary"])}</p><h2>Eligibility</h2>'
            f'<pre style="white-space:pre-wrap">{e(t["criteria"])}</pre>'
            f'<p>Original: https://clinicaltrials.gov/study/{t["id"]}</p>')


def fetch_contacts(nct_id):
    url = f"https://clinicaltrials.gov/api/v2/studies/{nct_id}"

    response = requests.get(url, timeout=20)
    response.raise_for_status()

    study = response.json()
    module = study.get("protocolSection", {}).get("contactsLocationsModule", {})

    contacts = []

    # Central contacts for the overall study
    for person in module.get("centralContacts", []):
        contacts.append({
            "name": person.get("name"),
            "role": person.get("role"),
            "phone": person.get("phone"),
            "email": person.get("email"),
            "location": "Central study contact",
        })

    # Contacts for individual study locations
    for place in module.get("locations", []):
        location = ", ".join(
            value for value in [
                place.get("facility"),
                place.get("city"),
                place.get("country"),
            ] if value
        )

        for person in place.get("contacts", []):
            contacts.append({
                "name": person.get("name"),
                "role": person.get("role"),
                "phone": person.get("phone"),
                "email": person.get("email"),
                "location": location or "Study location",
            })

    # Remove duplicate entries
    unique_contacts = []
    seen = set()

    for person in contacts:
        contact_key = (
            person["name"],
            person["phone"],
            person["email"],
            person["location"],
        )

        if contact_key not in seen:
            seen.add(contact_key)
            unique_contacts.append(person)

    return unique_contacts

def card(t, note=None, score=None, where="find"):
    key = f"{where}{t['id']}"
    with st.container(border=True):
        tags = f'<span class="tag live">{nice(t["status"])}</span><span class="tag dark">{nice(t.get("study_type", "Study"))}</span>'
        if score is not None:
            tags += f'<span class="tag light">{match_label(score)}</span>'
        tags += "".join(f'<span class="tag light">{html.escape(c)}</span>' for c in t.get("countries", [])[:4])
        st.markdown(f'{tags}<h3>{html.escape(t["title"])}</h3><span class="nct">{t["id"]}</span>', unsafe_allow_html=True)
        st.markdown(f'**Sponsor:** {t.get("sponsor", "Not listed")}')
        with st.expander("Contact the study team"):
            cached_contacts = st.session_state.contact_cache.get(t["id"])

            if cached_contacts is None:
                if st.button("Load contact details", key=f"contact{key}"):
                    try:
                        with st.spinner("Retrieving study contact details..."):
                            st.session_state.contact_cache[t["id"]] = fetch_contacts(t["id"])
                        st.rerun()

                    except requests.RequestException:
                        st.error("Could not retrieve contact details. Please try again.")

                st.caption(
                    "Contact details are retrieved from the individual "
                    "ClinicalTrials.gov record when requested."
                )

            elif not cached_contacts:
                st.info("Contact details: Not listed.")

            else:
                for person in cached_contacts:
                    st.markdown(f"**{person['name'] or 'Name not listed'}**")

                    if person["role"]:
                        st.caption(person["role"])

                    st.write("**Phone:**", person["phone"] or "Not listed")
                    st.write("**Email:**", person["email"] or "Not listed")
                    st.write("**Location:**", person["location"])

                    st.divider()
        if note:
            st.markdown(f'**AI verdict: {note.get("verdict", "")}**')

        with st.expander("Explanation and eligibility"):
            if note:
                st.write("**Why it came up:**", note.get("why", ""))
                st.write("**What to check:**", note.get("check", ""))
            st.write("**Study summary:**", t["summary"])
            st.text(t["criteria"])

        chosen, my_notes = [], ""
        with st.expander("Enquiry Checklist:"):
            questions = note.get("questions", []) if note else []
            questions = questions or ["Am I able to join this study?", "What would I need to do, and for how long?",
                                      "What are the possible risks and costs?"]
            for number, question in enumerate(questions):
                if st.checkbox(question, value=True, key=f"q{number}{key}"):
                    chosen.append(question)
            my_notes = st.text_area("My notes", key=f"n{key}")

        a, b, c = st.columns(3)
        saved = t["id"] in profile["saved"]
        if a.button("Remove saved" if saved else "Save trial", key=key):
            profile["saved"].remove(t["id"]) if saved else profile["saved"].append(t["id"])
            store()
            st.rerun()
        b.download_button("Download enquiry checklist", printable(t, chosen, my_notes), f"{t['id']}.html", "text/html", key=f"d{key}")
        c.link_button("Original study", f"https://clinicaltrials.gov/study/{t['id']}", type="primary")

def home():
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
    hero(f"{greeting}, {profile['name'] or 'researcher'}.", f"{profile['role']} workspace")
    kpis([("Trials", len(data), "in this sample"),
          ("Recruiting", int((data.status == "RECRUITING").sum()), "at time of download"),
          ("Saved", len(profile["saved"]), "your shortlist")])
    with st.expander("Your profile", expanded=not profile["name"]):
        with st.form("me"):
            name = st.text_input("First name", profile["name"])
            role = st.selectbox("Role", ["Student researcher", "Study coordinator", "Clinician", "Explorer"])
            if st.form_submit_button("Save profile"):
                profile.update(name=name, role=role)
                store()
                st.rerun()
    st.subheader("Saved trials")
    if not profile["saved"]:
        st.write("Nothing saved yet. Use Find trials and select Save trial.")
    for trial_id in list(profile["saved"]):
        if trial_id in trials:
            card(trials[trial_id], where="home")


def show(chart, title):
    with st.container(border=True):
        st.subheader(title)
        st.altair_chart(chart.properties(height=270))


def overview():
    hero("Research overview", "A saved sample of diabetes-related trials, not all trials worldwide.")
    places = data.explode("countries").dropna(subset=["countries"])
    kpis([("Trials", len(data), "sample size"), ("Countries", places.countries.nunique(), "with study sites"),
          ("Sponsors", data.sponsor.nunique(), "lead organisations"),
          ("Median size", f"{data.enrollment.median():.0f}", "listed enrolment")])

    ages = pd.DataFrame([{"Age": age, "Status": nice(s), "Trials": sum(
        (pd.isna(t["min_age_months"]) or age * 12 >= t["min_age_months"])
        and (pd.isna(t["max_age_months"]) or age * 12 <= t["max_age_months"])
        for t in trials.values() if t["status"] == s)}
        for s in data.status.unique() for age in range(0, 101, 5)])
    show(alt.Chart(ages).mark_line(point=True).encode(
        x="Age:Q", y="Trials:Q", color=alt.Color("Status:N", scale=alt.Scale(range=COLORS)),
        tooltip=["Age", "Status", "Trials"]), "Trials whose age limits include each age")

    a, b = st.columns([3, 2])
    top = places[places.countries.isin(places.countries.value_counts().head(8).index)]
    with a:
        show(alt.Chart(top.assign(status=top.status.map(nice))[["countries", "status"]]).mark_bar().encode(
            x=alt.X("count():Q", title="Trials"), y=alt.Y("countries:N", sort="-x", title=None),
            color=alt.Color("status:N", scale=alt.Scale(range=COLORS)), tooltip=["countries", "status", "count()"]),
            "Top countries by status")
    with b:
        show(alt.Chart(data[["study_type"]]).mark_arc(innerRadius=60).encode(
            theta="count():Q", color=alt.Color("study_type:N", title=None, scale=alt.Scale(range=COLORS)),
            tooltip=["study_type", "count()"]), "Study type")

    mix = data[["phases", "sponsor_type"]].explode("phases").fillna("Not listed")
    base = alt.Chart(mix).encode(x=alt.X("phases:N", title="Phase"), y=alt.Y("sponsor_type:N", title="Sponsor type"))
    show(base.mark_rect().encode(color=alt.Color("count():Q", scale=alt.Scale(range=["#F7E1ED", "#5C0F3B"])),
                                 tooltip=["phases", "sponsor_type", "count()"]), "Phase and sponsor heatmap")


def explore():
    hero("Explore trials", "Search and filter every study in the sample.")
    a, b = st.columns([2, 1])
    text = a.text_input("Search titles")
    country = b.multiselect("Country", sorted(data.countries.explode().dropna().unique()))
    view = data
    if text:
        view = view[view.title.str.contains(text, case=False, regex=False)]
    if country:
        view = view[view.countries.apply(lambda x: isinstance(x, list) and bool(set(x) & set(country)))]
    table = view[["id", "title", "status", "study_type", "sponsor", "enrollment"]]
    st.dataframe(table, hide_index=True, height=480)
    st.download_button("Download table (CSV)", table.to_csv(index=False), "trials.csv")


def find_matches(query, age, sex, limit):
    results = collection.query(query_embeddings=model.encode([query]), n_results=collection.count())
    matches = []
    for trial_id, distance in zip(results["ids"][0], results["distances"][0]):
        t = trials[trial_id]
        if passes_filters(t, age, sex):
            matches.append((trial_id, 1 - distance))
    return matches[:limit]


def explain(patient, matches):
    keys = ["id", "title", "status", "summary", "criteria"]
    records = [{k: trials[i][k] for k in keys} for i, _ in matches]
    prompt = f"""Made-up profile: {patient}
Use only the trial data. Do not decide eligibility or give medical advice.
Return a JSON list with keys "id", "verdict" (Possibly relevant, Appears not to fit, or Cannot join), "why", "check", and "questions" (a list of 3 short questions to ask the study team).
Use "Appears not to fit" if an exclusion criterion matches. Use "Cannot join" if only existing data is used.
Trials: {json.dumps(records)}"""
    client = genai.Client(http_options=types.HttpOptions(timeout=120000))

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            break
        except errors.ServerError:
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))

    return {item["id"]: item for item in json.loads(response.text)}

def find():
    hero("Find matching trials", "Research discovery only, not medical advice. Use made-up profiles.")
    left, right = st.columns([1, 2.4], gap="large")
    with left, st.form("patient"):
        condition = st.text_input("Condition", placeholder="Type 2 diabetes")
        age = st.number_input("Age", 0, 120, 45)
        sex = st.selectbox("Sex", ["Female", "Male"]).upper()
        history = st.text_area("History (made up)")
        limit = st.slider("Number of trials", 1, 10, 3)
        if st.form_submit_button("Find matching trials", type="primary") and condition.strip():
            matches = find_matches(f"{condition}. {history}", age, sex, limit)
            notes = {}
            try:
                with st.spinner("Writing explanations..."):
                    notes = explain(f"age {age}, sex {sex}, {condition}. {history}", matches)
            except Exception as error:
                st.warning("The AI explanation service is busy or unavailable. Your trial results are still shown. Please try again shortly.")
            st.session_state.results = (matches, notes)
    with right:
        matches, notes = st.session_state.get("results", ([], {}))
        if not matches:
            st.info("Enter a condition to see matching trials.")
        for trial_id, score in matches:
            card(trials[trial_id], notes.get(trial_id), score)


st.sidebar.title(APP)
st.sidebar.caption("Clinical research discovery")
st.navigation({
    "Workspace": [st.Page(home, title="Home", default=True), st.Page(find, title="Find trials")],
    "Insights": [st.Page(overview, title="Overview"), st.Page(explore, title="Explore trials")],
}).run()
st.sidebar.caption("Data: ClinicalTrials.gov. AI can be wrong. Not medical advice.")