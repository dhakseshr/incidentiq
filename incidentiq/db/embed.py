from pymongo import MongoClient
from dotenv import load_dotenv
import voyageai
import os

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI"))
db = client["incidentiq"]
vo = voyageai.Client(api_key=os.getenv("VOYAGE_API_KEY"))

def embed_incidents():
    incidents = list(db.incidents.find({"embedding": {"$exists": False}}))
    print(f"Found {len(incidents)} incidents to embed...")

    texts = [inc["text_for_embedding"] for inc in incidents]

    print("Calling Voyage AI...")
    result = vo.embed(texts, model="voyage-3", input_type="document")

    for i, inc in enumerate(incidents):
        db.incidents.update_one(
            {"_id": inc["_id"]},
            {"$set": {"embedding": result.embeddings[i]}}
        )
        print(f"  ✅ Embedded {inc['incident_id']} — {inc['title'][:50]}")

    print(f"\n✅ Done. All {len(incidents)} incidents now have embeddings.")

if __name__ == "__main__":
    embed_incidents()