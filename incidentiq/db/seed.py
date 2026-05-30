from pymongo import MongoClient
from datetime import datetime, timedelta
from dotenv import load_dotenv
import random
import os

load_dotenv()
client = MongoClient(os.getenv("MONGODB_URI"))
db = client["incidentiq"]

INCIDENTS = [
    {
        "title": "Redis OOM causing API gateway 503s",
        "root_cause": "Redis maxmemory limit hit due to session cache not expiring",
        "fix": "Increased maxmemory to 2GB, added TTL of 3600s to session keys",
        "services": ["api-gateway", "redis", "auth-service"],
        "error_pattern": "OOM command not allowed when used memory > maxmemory",
        "severity": "P1",
    },
    {
        "title": "PostgreSQL connection pool exhaustion",
        "root_cause": "Connection leak in payment service after timeout exception",
        "fix": "Added finally block to close connections, set pool size to 20",
        "services": ["payment-service", "postgres"],
        "error_pattern": "remaining connection slots reserved for superuser",
        "severity": "P1",
    },
    {
        "title": "Memory leak in order processing worker",
        "root_cause": "Large object not garbage collected in long-running loop",
        "fix": "Added explicit del and gc.collect() after batch processing",
        "services": ["order-worker", "rabbitmq"],
        "error_pattern": "MemoryError unable to allocate array",
        "severity": "P2",
    },
    {
        "title": "Cascading timeout from downstream ML service",
        "root_cause": "ML inference service response time increased 10x after model update",
        "fix": "Rolled back model version, added circuit breaker with 2s timeout",
        "services": ["ml-service", "recommendation-api", "frontend"],
        "error_pattern": "ReadTimeoutError HTTPConnectionPool read timed out",
        "severity": "P1",
    },
    {
        "title": "Disk full on log aggregation server",
        "root_cause": "Log rotation cron job silently failing for 3 weeks",
        "fix": "Fixed cron permissions, added disk usage alert at 80%",
        "services": ["log-aggregator", "monitoring"],
        "error_pattern": "No space left on device",
        "severity": "P2",
    },
    {
        "title": "SSL certificate expired on payment gateway",
        "root_cause": "Auto-renewal failed due to DNS misconfiguration",
        "fix": "Manually renewed cert, fixed DNS record, enabled auto-renewal alerts",
        "services": ["payment-gateway", "nginx"],
        "error_pattern": "SSL CERTIFICATE_VERIFY_FAILED certificate has expired",
        "severity": "P1",
    },
    {
        "title": "CPU throttling causing slow checkout",
        "root_cause": "Kubernetes CPU limit set too low for checkout service",
        "fix": "Increased CPU limit from 0.5 to 2 cores in deployment config",
        "services": ["checkout-service", "kubernetes"],
        "error_pattern": "container CPU throttling 95 percent",
        "severity": "P2",
    },
    {
        "title": "RabbitMQ queue depth spike causing delivery delays",
        "root_cause": "Consumer died silently, messages piling up unprocessed",
        "fix": "Restarted consumer, added dead letter queue and heartbeat check",
        "services": ["rabbitmq", "notification-service"],
        "error_pattern": "queue depth 50000 messages consumer count 0",
        "severity": "P2",
    },
    {
        "title": "Network partition between app and database",
        "root_cause": "Security group rule accidentally removed during infra update",
        "fix": "Restored security group rule, added infra change approval process",
        "services": ["app-server", "postgres", "vpc"],
        "error_pattern": "could not connect to server Connection refused port 5432",
        "severity": "P1",
    },
    {
        "title": "Elasticsearch heap exhaustion crashing search service",
        "root_cause": "Heap size not configured for new index size after data migration",
        "fix": "Increased JVM heap to 4GB, added index lifecycle management policy",
        "services": ["search-service", "elasticsearch"],
        "error_pattern": "java.lang.OutOfMemoryError Java heap space",
        "severity": "P1",
    },
    {
        "title": "Nginx upstream timeout on product listing page",
        "root_cause": "Upstream product-service response time exceeded proxy_read_timeout",
        "fix": "Increased proxy_read_timeout to 60s, optimised DB query with index",
        "services": ["nginx", "product-service", "postgres"],
        "error_pattern": "upstream timed out 110 Connection timed out",
        "severity": "P2",
    },
    {
        "title": "Kafka consumer lag causing stale order status",
        "root_cause": "Rebalance storm triggered by frequent pod restarts during deploy",
        "fix": "Added session.timeout.ms=60000, pinned consumer group to stable pods",
        "services": ["kafka", "order-status-service"],
        "error_pattern": "consumer group lag 2000000 messages partition 0",
        "severity": "P2",
    },
    {
        "title": "S3 rate limiting breaking image uploads",
        "root_cause": "All upload requests hitting single S3 key prefix, triggering throttle",
        "fix": "Randomised key prefix with hash, added exponential backoff on 503",
        "services": ["upload-service", "s3"],
        "error_pattern": "SlowDown reduce request rate 503",
        "severity": "P2",
    },
    {
        "title": "Auth service JWT secret rotation causing 401 storm",
        "root_cause": "New secret deployed without draining in-flight tokens from old secret",
        "fix": "Implemented dual-secret validation window of 5 minutes during rotation",
        "services": ["auth-service", "api-gateway"],
        "error_pattern": "JWT signature verification failed invalid signature",
        "severity": "P1",
    },
    {
        "title": "MongoDB replica set primary election lag",
        "root_cause": "Network blip caused primary stepdown, election took 30s",
        "fix": "Reduced electionTimeoutMillis to 5000, added priority weights to replicas",
        "services": ["mongodb", "order-service"],
        "error_pattern": "not master and slaveOk=false connection refused during election",
        "severity": "P1",
    },
    {
        "title": "Celery worker deadlock on inventory update",
        "root_cause": "Two tasks acquiring same DB row lock in opposite order",
        "fix": "Enforced consistent lock acquisition order, added lock timeout of 5s",
        "services": ["celery", "inventory-service", "postgres"],
        "error_pattern": "deadlock detected process waiting for ShareLock",
        "severity": "P1",
    },
    {
        "title": "Frontend build CDN cache poisoning",
        "root_cause": "Stale build artifacts cached at edge after failed deploy rollback",
        "fix": "Purged CDN cache, added cache-busting hash to asset filenames",
        "services": ["cdn", "frontend", "ci-cd"],
        "error_pattern": "asset hash mismatch 404 main.chunk.js not found",
        "severity": "P2",
    },
    {
        "title": "Kubernetes OOMKilled pods in user-service",
        "root_cause": "Memory limit too low after adding new in-memory cache layer",
        "fix": "Increased memory limit from 256Mi to 512Mi, added VPA recommendation",
        "services": ["user-service", "kubernetes"],
        "error_pattern": "OOMKilled exit code 137 container exceeded memory limit",
        "severity": "P2",
    },
    {
        "title": "gRPC connection pool starvation in internal APIs",
        "root_cause": "Long-running streaming RPCs holding connections indefinitely",
        "fix": "Added max_age of 300s to gRPC channel, enforced keepalive timeout",
        "services": ["grpc-gateway", "pricing-service"],
        "error_pattern": "rpc error code Unavailable desc connection refused",
        "severity": "P1",
    },
    {
        "title": "Prometheus scrape timeout cascading to Alertmanager",
        "root_cause": "Scrape target returning slow metrics due to unoptimised cardinality",
        "fix": "Dropped high-cardinality labels, reduced scrape interval to 30s",
        "services": ["prometheus", "alertmanager", "monitoring"],
        "error_pattern": "context deadline exceeded scrape timeout 10s",
        "severity": "P2",
    },
    {
        "title": "MySQL replication lag breaking read replicas",
        "root_cause": "Large batch DELETE query created binlog event exceeding max_allowed_packet",
        "fix": "Chunked DELETE into batches of 1000, increased max_allowed_packet to 64MB",
        "services": ["mysql", "analytics-service"],
        "error_pattern": "Slave SQL thread stopped error reading relay log event",
        "severity": "P1",
    },
    {
        "title": "Docker registry push failure blocking CI pipeline",
        "root_cause": "Registry disk full due to untagged image accumulation over 6 months",
        "fix": "Ran registry garbage collection, added image retention policy of 30 days",
        "services": ["docker-registry", "ci-cd"],
        "error_pattern": "received unexpected HTTP status 500 Internal Server Error push",
        "severity": "P2",
    },
    {
        "title": "Rate limiter Redis key expiry bug causing lockouts",
        "root_cause": "Rate limiter using wrong key TTL — 1s instead of 60s — resetting too fast",
        "fix": "Fixed TTL constant in rate-limiter config, cleared affected Redis keys",
        "services": ["rate-limiter", "redis", "api-gateway"],
        "error_pattern": "429 Too Many Requests user locked out rate limit exceeded",
        "severity": "P1",
    },
    {
        "title": "Email delivery failure due to SMTP relay blacklist",
        "root_cause": "Outbound IP added to Spamhaus blocklist after compromised account sent spam",
        "fix": "Rotated outbound IP, submitted delisting request, enabled DMARC enforcement",
        "services": ["email-service", "smtp-relay"],
        "error_pattern": "550 5.7.1 Service unavailable IP listed at Spamhaus",
        "severity": "P1",
    },
    {
        "title": "Terraform state lock preventing infra deployments",
        "root_cause": "Previous apply crashed mid-run, leaving DynamoDB state lock unreleased",
        "fix": "Manually released lock via terraform force-unlock, verified state consistency",
        "services": ["terraform", "dynamodb", "ci-cd"],
        "error_pattern": "Error locking state Error acquiring the state lock",
        "severity": "P2",
    },
    {
        "title": "WebSocket connection drops under load",
        "root_cause": "Load balancer idle timeout shorter than client keepalive interval",
        "fix": "Increased ALB idle timeout to 300s, added client-side reconnect logic",
        "services": ["websocket-service", "load-balancer"],
        "error_pattern": "WebSocket connection closed unexpectedly code 1006",
        "severity": "P2",
    },
    {
        "title": "Istio sidecar injection causing pod startup failures",
        "root_cause": "Envoy proxy starting before application container ready, failing health check",
        "fix": "Added holdApplicationUntilProxyStarts: true to Istio config",
        "services": ["istio", "kubernetes", "api-service"],
        "error_pattern": "Readiness probe failed connection refused port 8080",
        "severity": "P1",
    },
    {
        "title": "Snowflake warehouse auto-suspend blocking analytics jobs",
        "root_cause": "Warehouse suspending mid-query due to 1-minute auto-suspend setting",
        "fix": "Increased auto-suspend to 10 minutes, added retry logic in job runner",
        "services": ["snowflake", "analytics-pipeline"],
        "error_pattern": "Warehouse suspended resuming warehouse query failed",
        "severity": "P2",
    },
    {
        "title": "API pagination bug causing infinite loop in data sync",
        "root_cause": "next_cursor not advancing when result set size equals page_size exactly",
        "fix": "Fixed cursor logic to use last item ID instead of offset, added loop guard",
        "services": ["sync-service", "external-api"],
        "error_pattern": "infinite loop detected same cursor returned 100 iterations",
        "severity": "P2",
    },
    {
        "title": "HAProxy backend health check false positives",
        "root_cause": "Health check endpoint doing DB query, timing out under load and marking backend down",
        "fix": "Changed health check to lightweight /ping endpoint, no DB dependency",
        "services": ["haproxy", "backend-service"],
        "error_pattern": "backend server marked DOWN check failed timeout",
        "severity": "P1",
    },
    {
        "title": "Vault secret lease expiry crashing microservices",
        "root_cause": "Services not renewing Vault leases — renewal logic missing after refactor",
        "fix": "Added lease renewal loop with 70% TTL renewal trigger in all services",
        "services": ["vault", "payment-service", "user-service"],
        "error_pattern": "permission denied token expired please reauthenticate",
        "severity": "P1",
    },
    {
        "title": "GCP Cloud SQL failover taking 3 minutes",
        "root_cause": "Automatic failover triggered by maintenance window, app not handling reconnect",
        "fix": "Added connection retry with exponential backoff, set connect_timeout=10",
        "services": ["cloud-sql", "backend-service"],
        "error_pattern": "Can't connect to MySQL server on host connection refused 111",
        "severity": "P1",
    },
    {
        "title": "Node.js event loop blocked by synchronous crypto",
        "root_cause": "bcrypt hash using sync version in request handler, blocking entire event loop",
        "fix": "Replaced bcrypt.hashSync with bcrypt.hash async version across all handlers",
        "services": ["user-service", "nodejs"],
        "error_pattern": "event loop lag 5000ms request queue depth 10000",
        "severity": "P1",
    },
    {
        "title": "Airflow DAG backfill overwhelming task queue",
        "root_cause": "Manual backfill triggered for 180 days, spawned 3600 concurrent tasks",
        "fix": "Added max_active_runs=5 to DAG config, re-ran backfill in controlled batches",
        "services": ["airflow", "celery", "postgres"],
        "error_pattern": "DAG queue depth 3600 tasks workers unresponsive",
        "severity": "P2",
    },
    {
        "title": "Grafana dashboard causing DB query storm",
        "root_cause": "Auto-refresh set to 5s on dashboard with 40 panels each running full-table scan",
        "fix": "Added query caching, changed auto-refresh to 60s, added LIMIT to queries",
        "services": ["grafana", "postgres", "monitoring"],
        "error_pattern": "too many connections FATAL remaining connection slots 0",
        "severity": "P2",
    },
    {
        "title": "Stripe webhook delivery failures causing order state mismatch",
        "root_cause": "Webhook endpoint returning 200 before processing, Stripe marking success on timeout",
        "fix": "Moved processing to async queue, endpoint now returns 200 only after enqueue",
        "services": ["payment-service", "stripe", "order-service"],
        "error_pattern": "webhook delivery failed 5 retries order status PENDING not updating",
        "severity": "P1",
    },
    {
        "title": "Kubernetes PVC stuck in Terminating state",
        "root_cause": "Finalizer not removed after pod deletion, PVC held by orphaned volume attachment",
        "fix": "Manually removed kubernetes.io/pvc-protection finalizer, deleted orphaned attachment",
        "services": ["kubernetes", "storage"],
        "error_pattern": "PersistentVolumeClaim stuck Terminating 48h deletion blocked",
        "severity": "P2",
    },
    {
        "title": "CDN origin shield misconfiguration causing cache stampede",
        "root_cause": "Origin shield disabled after region migration, all requests hitting origin directly",
        "fix": "Re-enabled origin shield in new region, added stale-while-revalidate header",
        "services": ["cdn", "origin-server"],
        "error_pattern": "origin error rate 80 percent cache hit ratio dropped to 5 percent",
        "severity": "P1",
    },
    {
        "title": "Python asyncio task leak in WebSocket handler",
        "root_cause": "Disconnected clients not cancelling background tasks, tasks accumulating indefinitely",
        "fix": "Added on_disconnect cleanup to cancel all tasks per client session",
        "services": ["websocket-service", "python"],
        "error_pattern": "asyncio task count 50000 memory growing unbounded",
        "severity": "P2",
    },
    {
        "title": "PagerDuty escalation misconfiguration causing missed alerts",
        "root_cause": "On-call schedule timezone set to UTC instead of IST, alerts firing at wrong time",
        "fix": "Fixed schedule timezone to Asia/Kolkata, tested with drill alert",
        "services": ["pagerduty", "alertmanager"],
        "error_pattern": "alert fired no acknowledgement 30 minutes escalation not triggered",
        "severity": "P1",
    },
    {
        "title": "Fluentd log pipeline dropping messages under load",
        "root_cause": "Fluentd buffer size too small for peak log volume, overflow dropping tail",
        "fix": "Increased buffer_chunk_limit to 256MB, added flush_interval 5s",
        "services": ["fluentd", "log-aggregator", "elasticsearch"],
        "error_pattern": "buffer full dropping tail chunk log loss detected",
        "severity": "P2",
    },
    {
        "title": "Go routine leak in order event listener",
        "root_cause": "Goroutine spawned per event never exiting — channel never closed on error path",
        "fix": "Added context cancellation and defer close on all error paths in listener",
        "services": ["order-event-service", "golang"],
        "error_pattern": "goroutine count 100000 memory 8GB RSS growing unbounded",
        "severity": "P1",
    },
    {
        "title": "AWS SQS dead-letter queue filling silently",
        "root_cause": "Message processing failing due to schema change, DLQ alarm threshold never set",
        "fix": "Fixed schema deserialiser, set DLQ CloudWatch alarm at depth > 100",
        "services": ["sqs", "worker-service", "aws"],
        "error_pattern": "DLQ depth 50000 messages no alarm triggered processing silently failing",
        "severity": "P2",
    },
    {
        "title": "Django ORM N+1 query degrading list endpoint",
        "root_cause": "Missing select_related on ForeignKey causing 1 query per row in list view",
        "fix": "Added select_related('user','category') to queryset, verified query count dropped",
        "services": ["django", "postgres", "product-service"],
        "error_pattern": "endpoint latency 8000ms 500 queries per request N+1 detected",
        "severity": "P2",
    },
    {
        "title": "Consul service discovery returning stale health checks",
        "root_cause": "Consul agent clock skew causing TTL-based checks to expire incorrectly",
        "fix": "Synced NTP across all nodes, switched health check to HTTP type",
        "services": ["consul", "service-mesh"],
        "error_pattern": "service deregistered due to TTL expiry check passing node healthy",
        "severity": "P1",
    },
    {
        "title": "Spark job OOM killing executor nodes",
        "root_cause": "Skewed partition with one key containing 80% of dataset rows",
        "fix": "Added salting to partition key, repartitioned to 200 partitions",
        "services": ["spark", "data-pipeline", "hdfs"],
        "error_pattern": "ExecutorLostFailure executor exited due to OutOfMemoryError",
        "severity": "P1",
    },
    {
        "title": "Firebase Cloud Messaging token invalidation causing push drop",
        "root_cause": "App reinstall not refreshing FCM token in user profile, old tokens accumulating",
        "fix": "Added token refresh on app open, cleanup job to remove tokens older than 30 days",
        "services": ["fcm", "notification-service", "mobile"],
        "error_pattern": "FCM error INVALID_REGISTRATION push delivery rate 20 percent",
        "severity": "P2",
    },
    {
        "title": "Traefik middleware panic crashing reverse proxy",
        "root_cause": "Nil pointer dereference in custom auth middleware on malformed Authorization header",
        "fix": "Added nil check before header parse, added recover middleware to catch panics",
        "services": ["traefik", "api-gateway"],
        "error_pattern": "panic runtime error invalid memory address nil pointer dereference",
        "severity": "P1",
    },
    {
        "title": "PostgreSQL autovacuum not running on high-write table",
        "root_cause": "autovacuum_vacuum_scale_factor too high for table size, dead tuples accumulating",
        "fix": "Set autovacuum_vacuum_scale_factor=0.01 per-table, ran manual VACUUM ANALYZE",
        "services": ["postgres", "transaction-service"],
        "error_pattern": "table bloat 10GB query plan switching to seq scan performance degraded",
        "severity": "P2",
    },
    {
        "title": "MinIO object storage returning 503 under high concurrency",
        "root_cause": "Concurrent upload limit hit, no retry logic in client causing immediate failures",
        "fix": "Increased MinIO server concurrency limit, added retry with jitter in upload client",
        "services": ["minio", "media-service"],
        "error_pattern": "503 Service Unavailable Storage server too many requests",
        "severity": "P2",
    },
    {
        "title": "Datadog agent consuming 100% CPU on metric-heavy host",
        "root_cause": "Custom check running expensive regex on every log line at 15s interval",
        "fix": "Rewrote check using compiled regex, changed interval to 60s",
        "services": ["datadog-agent", "monitoring"],
        "error_pattern": "datadog-agent CPU 100 percent host performance degraded",
        "severity": "P2",
    },
]


def seed_incidents():
    db.incidents.drop()
    docs = []
    base_date = datetime.now() - timedelta(days=180)
    engineers = ["alice", "bob", "carol", "dave", "eve", "frank"]

    for i, template in enumerate(INCIDENTS):
        doc = {
            **template,
            "incident_id": f"INC-{1000 + i}",
            "occurred_at": base_date + timedelta(days=i * 3 + random.randint(0, 2)),
            "duration_minutes": random.randint(15, 90),
            "on_call_engineer": random.choice(engineers),
            "text_for_embedding": (
                f"{template['title']} "
                f"{template['root_cause']} "
                f"{template['error_pattern']} "
                f"{' '.join(template['services'])}"
            ),
        }
        docs.append(doc)

    db.incidents.insert_many(docs)
    print(f"✅ Inserted {len(docs)} incidents")


def seed_metrics():
    db.metrics.drop()
    services = [
        "api-gateway", "payment-service", "order-worker",
        "auth-service", "redis", "postgres", "ml-service",
    ]
    docs = []

    for service in services:
        for minutes_ago in range(60, 0, -1):
            docs.append({
                "service": service,
                "timestamp": datetime.now() - timedelta(minutes=minutes_ago),
                "error_rate": round(random.uniform(0.001, 0.01), 4),
                "latency_p99_ms": round(random.uniform(80, 150), 1),
                "memory_percent": round(random.uniform(30, 55), 1),
                "cpu_percent": round(random.uniform(15, 40), 1),
                "status": "healthy",
            })

    db.metrics.insert_many(docs)
    print(f"✅ Inserted {len(docs)} metric datapoints")


if __name__ == "__main__":
    seed_incidents()
    seed_metrics()
    print("\n✅ Database seeded successfully")
    print("Next step: run  python3 db/embed.py  to generate vector embeddings")