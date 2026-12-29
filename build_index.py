import json
import chromadb
from sentence_transformers import SentenceTransformer

with open("trials_clean.json") as file:
    trials = json.load(file)

model = SentenceTransformer("all-MiniLM-L6-v2")

ids = []
texts = []
details = []
for trial in trials:
    ids.append(trial["id"])
    texts.append(trial["title"] + ". " + trial["summary"])
    details.append({"title": trial["title"], "status": trial["status"]})

embeddings = model.encode(texts)

client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_or_create_collection("trials", metadata={"hnsw:space": "cosine"})
collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=details)

print("Stored:", collection.count())