from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

sentence = "Treatments that help control blood sugar"
embedding = model.encode(sentence)

print(type(embedding))
print(len(embedding))
print(embedding[:5])
query = model.encode("Treatments that help control blood sugar")
related = model.encode("Therapies for glycemic regulation in diabetes")
unrelated = model.encode("How to repair a bicycle tyre")

print("Related:", model.similarity(query, related))
print("Unrelated:", model.similarity(query, unrelated))