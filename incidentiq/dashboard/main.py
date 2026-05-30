from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from dotenv import load_dotenv
from agent.loop import run_agent
import threading, os

load_dotenv()
db = MongoClient(os.getenv("MONGODB_URI"))["incidentiq"]
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SCENARIOS = [
    {
        "title": "Redis memory spike causing auth service 503s",
        "error_message": "OOM command not allowed when used memory > maxmemory",
        "services": ["auth-service", "redis"],
        "error_rate": 0.45,
        "latency_ms": 8500,
        "memory_percent": 97.3,
    },
    {
        "title": "PostgreSQL connection pool exhausted in payment service",
        "error_message": "remaining connection slots reserved for superuser",
        "services": ["payment-service", "postgres"],
        "error_rate": 0.38,
        "latency_ms": 12000,
        "memory_percent": 78.1,
    },
    {
        "title": "ML service timeout cascading to recommendation API",
        "error_message": "ReadTimeoutError HTTPConnectionPool read timed out",
        "services": ["ml-service", "recommendation-api"],
        "error_rate": 0.61,
        "latency_ms": 15000,
        "memory_percent": 65.0,
    }
]


def serialize(doc):
    doc["_id"] = str(doc["_id"])
    for k, v in doc.items():
        if hasattr(v, "isoformat"):
            doc[k] = v.isoformat()
    return doc


@app.post("/trigger/{scenario_index}")
def trigger(scenario_index: int = 0):
    scenario = SCENARIOS[scenario_index % len(SCENARIOS)]
    alert = {**scenario, "detected_at": __import__("datetime").datetime.now().isoformat()}
    threading.Thread(target=run_agent, args=(alert,), daemon=True).start()
    return {"status": "triggered", "scenario": scenario["title"]}


@app.get("/incidents")
def get_incidents():
    docs = list(db.alerts.find().sort("created_at", -1).limit(20))
    return [serialize(d) for d in docs]


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str):
    doc = db.alerts.find_one({"incident_id": incident_id})
    return serialize(doc) if doc else {"error": "not found"}


@app.get("/health")
def health():
    return {"status": "ok"}