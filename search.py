import chromadb
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_collection("trials")

query = input("Describe a made-up patient: ")
results = collection.query(query_embeddings=model.encode([query]), n_results=5)

for trial_id, info, distance in zip(results["ids"][0], results["metadatas"][0], results["distances"][0]):
    print(trial_id, round(1 - distance, 2), info["title"])