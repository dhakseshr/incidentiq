from google import genai
from datetime import datetime
from dotenv import load_dotenv
from agent.tools import (
    find_similar_incidents,
    get_correlated_metrics,
    create_gitlab_mr,
    save_postmortem,
    send_slack_alert
)
from pymongo import MongoClient
import json, os

load_dotenv()

gemini = genai.Client(
    vertexai=True,
    project=os.getenv("GOOGLE_CLOUD_PROJECT"),
    location=os.getenv("GOOGLE_CLOUD_LOCATION")
)
mongo = MongoClient(os.getenv("MONGODB_URI"))
db = mongo["incidentiq"]


def ask_gemini(prompt: str) -> str:
    response = gemini.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text


def run_agent(alert: dict) -> dict:
    print(f"\n{'='*60}")
    print(f"AGENT ACTIVATED: {alert['title']}")
    print(f"{'='*60}")

    incident_id = f"INC-LIVE-{int(datetime.now().timestamp())}"
    reasoning_trace = []

    # ── STEP 1: Parse alert ──────────────────────────────────
    print("\n[Step 1/5] Parsing alert...")
    step1_prompt = f"""You are IncidentIQ, an autonomous incident response agent.

Analyze this production alert and extract:
1. Affected services (list)
2. Severity (P1 or P2)
3. A short search query to find similar past incidents

Alert:
{json.dumps(alert, indent=2)}

Respond ONLY as valid JSON with no markdown:
{{"affected_services": ["..."], "severity": "P1", "search_query": "..."}}"""

    step1_raw = ask_gemini(step1_prompt)
    step1_raw = step1_raw.replace("```json", "").replace("```", "").strip()
    step1 = json.loads(step1_raw)
    reasoning_trace.append({
        "step": 1,
        "name": "Parse alert",
        "output": step1
    })
    print(f"   Services: {step1['affected_services']}")
    print(f"   Severity: {step1['severity']}")

    # ── STEP 2: Vector search ────────────────────────────────
    print("\n[Step 2/5] Searching historical incidents...")
    similar = find_similar_incidents(step1["search_query"])
    top_score = similar[0]["score"] if similar else 0
    confidence_label = (
        "HIGH" if top_score > 0.85
        else "MEDIUM" if top_score > 0.65
        else "LOW — novel incident"
    )
    reasoning_trace.append({
        "step": 2,
        "name": "Vector search",
        "output": similar,
        "confidence": confidence_label
    })
    if similar:
        print(f"   Best match ({top_score:.3f}): {similar[0]['title']}")
        print(f"   Confidence: {confidence_label}")
    else:
        print("   No similar incidents found")

    # ── STEP 3: Metrics correlation ──────────────────────────
    print("\n[Step 3/5] Correlating metrics...")
    metrics = get_correlated_metrics(step1["affected_services"])
    reasoning_trace.append({
        "step": 3,
        "name": "Metrics correlation",
        "output": metrics
    })
    for svc, m in metrics.items():
        print(f"   {svc}: error_rate={m['max_error_rate']:.3%}, "
              f"latency={m['max_latency']:.0f}ms, "
              f"memory={m['max_memory']:.1f}%")

    # ── STEP 4: Root cause + fix ─────────────────────────────
    print("\n[Step 4/5] Generating root cause and fix...")
    step4_prompt = f"""You are IncidentIQ. Analyze this incident completely.

CURRENT ALERT:
{json.dumps(alert, indent=2)}

SIMILAR PAST INCIDENTS (from vector search):
{json.dumps(similar, indent=2)}

CURRENT METRICS:
{json.dumps(metrics, indent=2)}

Provide a complete incident analysis. Respond ONLY as valid JSON with no markdown:
{{
  "root_cause": "precise technical root cause",
  "confidence": 0.0,
  "proposed_fix": "exact fix steps",
  "branch_name": "fix/incident-short-slug",
  "postmortem": {{
    "title": "...",
    "impact": "...",
    "root_cause": "...",
    "resolution": "...",
    "action_items": ["..."]
  }}
}}"""

    step4_raw = ask_gemini(step4_prompt)
    step4_raw = step4_raw.replace("```json", "").replace("```", "").strip()
    step4 = json.loads(step4_raw)
    reasoning_trace.append({
        "step": 4,
        "name": "Root cause analysis",
        "output": step4
    })
    print(f"   Root cause: {step4['root_cause'][:80]}...")
    print(f"   Confidence: {step4['confidence']:.0%}")

    # ── STEP 5: Take action ──────────────────────────────────
    print("\n[Step 5/5] Taking action...")

    mr = create_gitlab_mr(
        incident_id=incident_id,
        title=alert["title"],
        proposed_fix=step4["proposed_fix"],
        branch_name=step4["branch_name"]
    )
    mr_url = mr.get("web_url", "N/A")
    print(f"   GitLab MR: {mr_url}")

    pm_id = save_postmortem(incident_id, step4["postmortem"])
    print(f"   Post-mortem saved: {pm_id}")

    slack_msg = (
        f"*{alert['title']}*\n"
        f"Root cause: {step4['root_cause']}\n"
        f"Confidence: {step4['confidence']:.0%}\n"
        f"MR: {mr_url}"
    )
    send_slack_alert(slack_msg, step1["severity"])
    print(f"   Slack alert sent")

    reasoning_trace.append({
        "step": 5,
        "name": "Actions taken",
        "output": {
            "gitlab_mr": mr_url,
            "postmortem_id": pm_id,
            "slack_sent": True
        }
    })

    db.alerts.insert_one({
        "incident_id": incident_id,
        "alert": alert,
        "reasoning_trace": reasoning_trace,
        "resolution": step4,
        "mr_url": mr_url,
        "severity": step1["severity"],
        "created_at": datetime.now(),
        "status": "resolved"
    })

    print(f"\n✅ INCIDENT RESOLVED: {incident_id}")
    print(f"{'='*60}\n")

    return {
        "incident_id": incident_id,
        "reasoning_trace": reasoning_trace,
        "resolution": step4,
        "mr_url": mr_url
    }