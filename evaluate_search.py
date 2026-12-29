import json
import chromadb
from sentence_transformers import SentenceTransformer

queries = [
    "type 2 diabetes medication", "type 1 diabetes in children", "diet for blood sugar control",
    "exercise and diabetes", "diabetic foot ulcers", "diabetes and kidney disease",
    "gestational diabetes during pregnancy", "diabetes prevention in prediabetes",
    "continuous glucose monitoring", "diabetic eye disease",
]

model = SentenceTransformer("all-MiniLM-L6-v2")
collection = chromadb.PersistentClient(path="chroma_db").get_collection("trials")

precisions, reciprocal_ranks, log = [], [], []
for query in queries:
    results = collection.query(query_embeddings=model.encode([query]), n_results=3)
    marks = []
    for trial_id, info in zip(results["ids"][0], results["metadatas"][0]):
        print(f"\nQuery: {query}\n{trial_id}: {info['title']}")
        answer = ""
        while answer not in ["y", "n"]:
            answer = input("Relevant? (y/n): ").strip().lower()
        marks.append(answer == "y")
        log.append({"query": query, "id": trial_id, "relevant": answer == "y"})

    precisions.append(sum(marks) / 3)
    reciprocal_ranks.append(next((1 / rank for rank, m in enumerate(marks, 1) if m), 0))

with open("evaluation_results.json", "w") as file:
    json.dump(log, file, indent=2)

print("\nPrecision@3:", round(sum(precisions) / len(queries), 2))
print("MRR@3:", round(sum(reciprocal_ranks) / len(queries), 2))