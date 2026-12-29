import json
import chromadb
from sentence_transformers import SentenceTransformer

with open("trials_clean.json") as file:
    trials = json.load(file)
by_id = {trial["id"]: trial for trial in trials}

model = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_collection("trials")

months = int(input("Age in years: ")) * 12
sex = input("Sex (male/female): ").strip().upper()
query = input("Condition and history: ")

results = collection.query(query_embeddings=model.encode([query]), n_results=collection.count())

shown = 0
for trial_id, distance in zip(results["ids"][0], results["distances"][0]):
    trial = by_id[trial_id]
    low = trial["min_age_months"]
    high = trial["max_age_months"]

    if low is not None and months < low:
        continue
    if high is not None and months > high:
        continue
    if trial["sex"] not in ["ALL", sex]:
        continue

    print(trial_id, round(1 - distance, 2), trial["title"])
    shown += 1
    if shown == 5:
        break