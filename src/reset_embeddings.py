from database import get_client

client = get_client()
docs = client.collection("jobs").stream()
count = 0
for doc in docs:
    doc.reference.update({"embedding": None, "score": None})
    count += 1
print(f"Embeddings reseteados: {count} ofertas")