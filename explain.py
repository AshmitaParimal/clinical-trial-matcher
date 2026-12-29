from google.genai import types
import json
import chromadb
from dotenv import load_dotenv
from google import genai
from sentence_transformers import SentenceTransformer

load_dotenv()

with open("trials_clean.json") as file:
    by_id = {trial["id"]: trial for trial in json.load(file)}

model = SentenceTransformer("all-MiniLM-L6-v2")
collection = chromadb.PersistentClient(path="chroma_db").get_collection("trials")

age = int(input("Age in years: "))
sex = input("Sex (male/female): ").strip().upper()
history = input("Made-up condition and history: ")

results = collection.query(query_embeddings=model.encode([history]), n_results=collection.count())

matches = []
for trial_id in results["ids"][0]:
    trial = by_id[trial_id]
    low = trial["min_age_months"]
    high = trial["max_age_months"]
    if low is not None and age * 12 < low:
        continue
    if high is not None and age * 12 > high:
        continue
    if trial["sex"] not in ["ALL", sex]:
        continue
    matches.append(trial)
    if len(matches) == 3:
        break

prompt = f"""Profile (made up): age {age}, sex {sex}, {history}.
Start each trial with its exact ID and title.
If the profile matches an exclusion criterion, begin with "Appears not to fit" and say why.
NOT_YET_RECRUITING means recruitment has not opened yet. It is different from a study that only uses existing data.
If a study only uses existing data, say that nobody new can join. For every trial, after any warning, still give "Relevance" and "What still needs checking".

Trials:
{json.dumps(matches, indent=2)}"""

client = genai.Client(http_options=types.HttpOptions(timeout=120000))

print("\nAsking Gemini, please wait...\n")
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
)
print(response.text)
print("\nFor research discovery only, not medical advice.")