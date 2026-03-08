import csv
import json
import os
import redis
from kubernetes import client, config

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
WORKER_IMAGE = os.environ.get("WORKER_IMAGE", "k8s-refresher-worker:latest")
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", 10))
DATA_FILE = os.path.join(os.path.dirname(__file__), "data.csv")


def load_chunks(path: str, chunk_size: int) -> list[list[dict]]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return [rows[i : i + chunk_size] for i in range(0, len(rows), chunk_size)]


def push_chunks_to_redis(r: redis.Redis, chunks: list[list[dict]]) -> list[str]:
    keys = []
    for i, chunk in enumerate(chunks):
        key = f"chunk:{i}"
        r.set(key, json.dumps(chunk))
        keys.append(key)
        print(f"[orchestrator] Stored {key!r} ({len(chunk)} rows)")
    return keys


def spawn_worker_job(batch_v1: client.BatchV1Api, chunk_key: str, job_index: int):
    job_name = f"worker-{job_index}"
    job = client.V1Job(
        metadata=client.V1ObjectMeta(name=job_name),
        spec=client.V1JobSpec(
            template=client.V1PodTemplateSpec(
                spec=client.V1PodSpec(
                    restart_policy="Never",
                    containers=[
                        client.V1Container(
                            name="worker",
                            image=WORKER_IMAGE,
                            image_pull_policy="Never",  # use local image (Docker Desktop)
                            env=[
                                client.V1EnvVar(name="REDIS_HOST", value=REDIS_HOST),
                                client.V1EnvVar(name="REDIS_PORT", value=str(REDIS_PORT)),
                                client.V1EnvVar(name="CHUNK_KEY", value=chunk_key),
                            ],
                        )
                    ],
                )
            ),
            backoff_limit=2,
        ),
    )
    batch_v1.create_namespaced_job(namespace="default", body=job)
    print(f"[orchestrator] Spawned Job {job_name!r} for {chunk_key!r}")


def main():
    chunks = load_chunks(DATA_FILE, CHUNK_SIZE)
    print(f"[orchestrator] {len(chunks)} chunks of up to {CHUNK_SIZE} rows each")

    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    keys = push_chunks_to_redis(r, chunks)

    # Load k8s config: in-cluster when running as a Pod, local kubeconfig otherwise
    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()

    batch_v1 = client.BatchV1Api()
    for i, key in enumerate(keys):
        spawn_worker_job(batch_v1, key, i)

    print("[orchestrator] All jobs spawned. Exiting.")


if __name__ == "__main__":
    main()
