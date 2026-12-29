import html
import json

import chromadb
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sentence_transformers import SentenceTransformer

load_dotenv()
st.set_page_config(page_title="Clinical Trial Matcher", page_icon="🧬", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600;700&family=Manrope:wght@400;600;700&display=swap');
.stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button {font-family: 'Manrope', sans-serif;}
h1, h2, h3, .hero, .card-title {font-family: 'Fraunces', serif !important;}
h2, h3 {color: #8FE3D0;}
.hero {font-size: clamp(2.2rem, 5vw, 3.8rem); font-weight: 700; line-height: 1.15;
  background: linear-gradient(90deg, #A99CFF, #5EEAD4, #FF9E8A);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
.sub {color: #B7BDDA; font-size: 1.1rem; max-width: 640px; margin-bottom: 1rem;}
.card-title {font-size: 1.25rem; color: #F4F2FF; margin: .5rem 0;}
.pill {display: inline-block; padding: 3px 12px; border-radius: 99px; margin-right: 8px; font-size: .8rem; font-weight: 700;}
.open {background: #123D38; color: #5EEAD4;}
.soon {background: #43301B; color: #FFC078;}
.info {background: #27234D; color: #C4BBFF;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_resources():
    with open("trials_clean.json") as file:
        by_id = {t["id"]: t for t in json.load(file)}
    model = SentenceTransformer("all-MiniLM-L6-v2")
    collection = chromadb.PersistentClient(path="chroma_db").get_collection("trials")
    return by_id, model, collection


def find_trials(query, age, sex, statuses, limit):
    results = collection.query(query_embeddings=model.encode([query]), n_results=collection.count())
    matches = []
    for trial_id, distance in zip(results["ids"][0], results["distances"][0]):
        trial = by_id[trial_id]
        low, high = trial["min_age_months"], trial["max_age_months"]
        if low is not None and age * 12 < low:
            continue
        if high is not None and age * 12 > high:
            continue
        if trial["sex"] not in ["ALL", sex] or trial["status"] not in statuses:
            continue
        matches.append((trial, 1 - distance))
        if len(matches) == limit:
            break
    return matches


def explain(profile, matches):
    prompt = f"""Made-up profile: {profile}
Use only the trial data. Do not decide eligibility or give medical advice.
Return a JSON list with one object per trial, with these keys:
"id", "verdict" (Possibly relevant, Appears not to fit, or Cannot join),
"why", "compatible" (criteria that appear to match), "check" (mismatches or unknowns).
Use "Appears not to fit" if an exclusion criterion matches.
Use "Cannot join" if the study only uses existing data.
NOT_YET_RECRUITING only means recruitment has not opened.

Trials: {json.dumps([trial for trial, score in matches])}"""
    client = genai.Client(http_options=types.HttpOptions(timeout=120000))
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return {item["id"]: item for item in json.loads(response.text)}


by_id, model, collection = load_resources()

st.markdown('<div class="hero">Clinical Trial Matcher</div>', unsafe_allow_html=True)
st.markdown('<div class="sub">Describe a fictional patient and explore clinical trials that may be relevant, with an AI explanation for each.</div>', unsafe_allow_html=True)
st.info("For research discovery only, not medical advice. Enter made-up information only.")

search_tab, about_tab = st.tabs(["Find trials", "How it works"])

with about_tab:
    st.write("1. Trial records come from ClinicalTrials.gov, saved as a local snapshot.")
    st.write("2. Sentence Transformers and ChromaDB rank trials by meaning.")
    st.write("3. Age, sex and status filters remove trials outside those limits.")
    st.write("4. Gemini explains each result. It can be wrong, so check the original record.")

with search_tab:
    left, right = st.columns([1, 2], gap="large")

    with left:
        st.subheader("Patient profile")
        with st.form("profile"):
            condition = st.text_input("Condition", placeholder="Type 2 diabetes")
            age = st.number_input("Age", 0, 120, 45)
            sex = st.selectbox("Sex", ["Female", "Male"]).upper()
            history = st.text_area("Additional history (made up)", placeholder="High blood pressure")
            statuses = st.multiselect("Recruitment status", ["RECRUITING", "NOT_YET_RECRUITING"],
                                      default=["RECRUITING", "NOT_YET_RECRUITING"])
            limit = st.slider("Number of results", 1, 5, 3)
            submitted = st.form_submit_button("Find matching trials", type="primary")

    with right:
        st.subheader("Matching results")
        if not submitted:
            st.write("Fill in the profile and select Find matching trials.")
        elif not condition.strip():
            st.warning("Enter a condition to search.")
        else:
            matches = find_trials(f"{condition}. {history}", age, sex, statuses, limit)
            if not matches:
                st.warning("No trials passed these filters. Try changing them.")
            else:
                notes = {}
                try:
                    with st.spinner("Writing explanations..."):
                        notes = explain(f"age {age}, sex {sex}, {condition}. {history}", matches)
                except Exception as error:
                    st.error(f"Explanations are unavailable: {error}")

                for trial, score in matches:
                    with st.container(border=True):
                        status_class = "open" if trial["status"] == "RECRUITING" else "soon"
                        st.markdown(
                            f'<span class="pill {status_class}">{trial["status"].replace("_", " ").title()}</span>'
                            f'<span class="pill info">{trial["id"]}</span>'
                            f'<span class="pill info">Text similarity {score:.2f}</span>'
                            f'<div class="card-title">{html.escape(trial["title"])}</div>',
                            unsafe_allow_html=True)
                        note = notes.get(trial["id"])
                        if note:
                            st.write("**AI verdict:**", note.get("verdict", ""))
                            st.write("**Why:**", note.get("why", ""))
                            st.write("**Appears compatible:**", note.get("compatible", ""))
                            st.write("**Still to check:**", note.get("check", ""))
                        with st.expander("Trial details and eligibility"):
                            st.write(trial["summary"])
                            st.text(trial["criteria"])
                        st.link_button("Open original record", f"https://clinicaltrials.gov/study/{trial['id']}")