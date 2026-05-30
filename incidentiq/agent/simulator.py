import time, os, threading
from datetime import datetime
from pymongo import MongoClient
from dotenv import load_dotenv
from agent.loop import run_agent

load_dotenv()
db = MongoClient(os.getenv("MONGODB_URI"))["incidentiq"]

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


def inject_outage(scenario_index: int = 0):
    scenario = SCENARIOS[scenario_index % len(SCENARIOS)]
    print(f"\n🔥 Injecting outage: {scenario['title']}")
    for service in scenario["services"]:
        db.metrics.insert_one({
            "service": service,
            "timestamp": datetime.now(),
            "error_rate": scenario["error_rate"],
            "latency_p99_ms": scenario["latency_ms"],
            "memory_percent": scenario["memory_percent"],
            "status": "critical",
            "error_message": scenario["error_message"],
            "OUTAGE_TRIGGER": True
        })
    print("   Bad metrics injected. Change stream will detect this...")


def watch_for_outages():
    print("👁  Change stream watcher running — waiting for anomalies...")
    pipeline = [{"$match": {"fullDocument.OUTAGE_TRIGGER": True}}]
    with db.metrics.watch(pipeline, full_document="updateLookup") as stream:
        for change in stream:
            doc = change["fullDocument"]
            if doc.get("error_rate", 0) > 0.10:
                print(f"\n🚨 Anomaly detected: {doc['service']} error_rate={doc['error_rate']:.0%}")
                alert = {
                    "title": doc.get("error_message", f"Service {doc['service']} degraded"),
                    "error_message": doc.get("error_message", ""),
                    "services": [doc["service"]],
                    "error_rate": doc["error_rate"],
                    "latency_ms": doc.get("latency_p99_ms", 0),
                    "memory_percent": doc.get("memory_percent", 0),
                    "detected_at": datetime.now().isoformat()
                }
                run_agent(alert)


if __name__ == "__main__":
    import sys
    scenario = int(sys.argv[1]) if len(sys.argv) > 1 else 0

    # Start watcher in background thread
    watcher = threading.Thread(target=watch_for_outages, daemon=True)
    watcher.start()

    time.sleep(1)
    inject_outage(scenario)

    # Keep alive until agent finishes
    time.sleep(60)