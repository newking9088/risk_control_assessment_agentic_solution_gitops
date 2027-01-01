# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28"]
# ///
"""Start a small Kubernetes cluster, and let Argo CD deploy the platform to it from GitHub.

    uv run demo.py                    start, and wait until the platform answers
    uv run demo.py --check            the same, then test it, and fail if something is wrong
    uv run demo.py --revision BRANCH  deploy another branch or commit of this repository
    uv run demo.py --build BRANCH     try a version of the application before its release
    uv run demo.py --set KEY=VALUE    change a setting of the chart, such as version=0.1.0
    uv run demo.py --stop             delete the cluster

It needs Docker with 4 GB of memory, most of it free. The cluster is one container, and nothing else
on the computer changes.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).parent
CLUSTER = "risk-gitops-demo"
URL = "http://localhost:3200"
ARGO_CD = "https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/core-install.yaml"
# The application's sample accounts exist only in a demo.
ANALYST = {"email": "analyst@example.com", "password": "Analyst1234!"}


def run(
    *command: str, text: str | None = None, fail: bool = True, seconds: int | None = None
) -> str:
    """Run a command and return its output. With fail=False, a failure returns what there is."""
    try:
        done = subprocess.run(
            command,
            input=text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=seconds,
        )
    except subprocess.TimeoutExpired:
        if fail:
            sys.exit(f"{' '.join(command)}\nNo answer after {seconds} seconds.")
        return ""
    if fail and done.returncode:
        sys.exit(f"{' '.join(command)}\n{done.stderr.strip()}")
    return done.stdout.strip()


def kubectl(*args: str, text: str | None = None, fail: bool = True) -> str:
    return run("docker", "exec", "-i", CLUSTER, "kubectl", *args, text=text, fail=fail, seconds=120)


def wait(what: str, ready, minutes: int = 10) -> None:
    print(f"  {what}", end="", flush=True)
    start = time.monotonic()
    while not ready():
        if run("docker", "inspect", CLUSTER, "--format", "{{.State.Status}}", fail=False, seconds=60) == "exited":
            sys.exit(f" FAILED\nThe cluster stopped. See: docker logs {CLUSTER}")
        if time.monotonic() - start > minutes * 60:
            print(" FAILED")
            print(kubectl("get", "applications,pods", "-A", fail=False))
            print(kubectl("get", "events", "-n", "risk-demo", "--sort-by=.lastTimestamp", fail=False)[-3000:])
            sys.exit(f"Gave up after {minutes} minutes: {what}")
        time.sleep(3)
    print(f" ({time.monotonic() - start:.0f} s)")


def start_cluster() -> None:
    state = run("docker", "ps", "-a", "--filter", f"name=^{CLUSTER}$", "--format", "{{.State}}")
    if state and state != "running":
        run("docker", "start", CLUSTER)
    elif not state:
        pins = (ROOT / ".github/scanners/Dockerfile").read_text(encoding="utf-8")
        image = re.search(r"^FROM (\S+) AS k3s$", pins, re.MULTILINE)[1]
        # A node in a container needs --privileged to start containers of its own.
        run(
            "docker", "run", "--detach", "--privileged", "--restart=on-failure", "--name", CLUSTER,
            "--publish", "127.0.0.1:3200:80", image,
            "server", "--disable=metrics-server",
        )  # fmt: skip
    wait("Starting the cluster", lambda: " Ready" in kubectl("get", "nodes", fail=False))


def install_argo_cd() -> None:
    manifest = httpx.get(ARGO_CD, follow_redirects=True, timeout=60).raise_for_status().text
    namespace = {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": "argocd"}}
    kubectl("apply", "-f", "-", text=json.dumps(namespace))
    kubectl("apply", "-n", "argocd", "--server-side", "--force-conflicts", "-f", "-", text=manifest)
    ready = "jsonpath={.items[*].status.containerStatuses[*].ready}"
    wait(
        "Installing Argo CD",
        lambda: "false" not in (got := kubectl("get", "pods", "-n", "argocd", "-o", ready, fail=False))
        and got.count("true") >= 4,
    )


def build(ref: str) -> list[str]:
    """Build the images from a branch of the application, and give them to the cluster."""
    values = (ROOT / "chart/values.yaml").read_text(encoding="utf-8")
    source = re.search(r"repository: (\S+)", values)[1]
    registry = re.search(r"^registry: (\S+)", values, re.MULTILINE)[1]
    for service in ("backend", "frontend", "auth-service"):
        print(f"  Building {service}", flush=True)
        image = f"{registry}-{service}:unreleased"
        run("docker", "build", "--quiet", "--tag", image, f"{source}#{ref}:{service}")
        with subprocess.Popen(["docker", "save", image], stdout=subprocess.PIPE) as saved:
            load = ["docker", "exec", "-i", CLUSTER, "ctr", "-n", "k8s.io", "images", "import", "-"]
            subprocess.run(load, stdin=saved.stdout, check=True, capture_output=True)
    return ["version=unreleased", f"demo.ref={ref}"]


def deploy(revision: str, settings: list[str]) -> None:
    """Make one application from the same parts as argocd/environments.yaml."""
    project = (ROOT / "argocd/project.yaml").read_text(encoding="utf-8")
    kubectl("apply", "-f", "-", text=project)
    parameters = [dict(zip(("name", "value"), item.split("=", 1))) for item in settings]
    application = {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "Application",
        "metadata": {"name": "risk-demo", "namespace": "argocd"},
        "spec": {
            "project": "risk-platform",
            "source": {
                "repoURL": re.search(r"https://\S+\.git", project)[0],
                "targetRevision": revision,
                "path": "chart",
                "helm": {"valueFiles": ["../environments/demo.yaml"], "parameters": parameters},
            },
            "destination": {"server": "https://kubernetes.default.svc", "namespace": "risk-demo"},
            "syncPolicy": {
                "automated": {"prune": True, "selfHeal": True},
                "syncOptions": ["CreateNamespace=true"],
                "retry": {"limit": 5},
            },
        },
    }
    kubectl("apply", "-f", "-", text=json.dumps(application))
    wait("Argo CD is deploying the platform", lambda: status() == "Synced Healthy Succeeded", 15)
    wait("The sample accounts can sign in", lambda: sign_in() is not None, 3)


def status() -> str:
    fields = "{.status.sync.status} {.status.health.status} {.status.operationState.phase}"
    command = ("application", "risk-demo", "-n", "argocd")
    found = kubectl("get", *command, "-o", f"jsonpath={fields}", fail=False)
    if found.startswith("Unknown"):
        # On a busy computer the first comparison can time out. The next one is minutes away.
        kubectl("annotate", *command, "argocd.argoproj.io/refresh=hard", "--overwrite", fail=False)
    return found


def sign_in() -> httpx.Client | None:
    http = httpx.Client(base_url=URL, headers={"Origin": URL}, timeout=60)
    try:
        return http if http.post("/api/auth/sign-in/email", json=ANALYST).is_success else None
    except httpx.TransportError:
        return None


def from_another_namespace(*services: str) -> list[str]:
    """Say for each service whether a pod in the default namespace can reach it."""
    script = "; ".join(
        f"wget -qO /dev/null -T 5 http://{name}.risk-demo:{port}/api/health && echo open || echo closed"
        for name, port in (service.split(":") for service in services)
    )
    pod = ("outside", "-n", "default")
    kubectl("delete", "pod", *pod, "--ignore-not-found")
    kubectl("run", *pod, "--image=alpine/git:v2.56.1", "--restart=Never", "--command", "--", "sh", "-c", script)
    phase = ("get", "pod", *pod, "-o", "jsonpath={.status.phase}")
    wait("Trying to get in from outside", lambda: kubectl(*phase, fail=False) == "Succeeded", 3)
    answers = kubectl("logs", *pod).split("\n")
    return [line for line in answers if line in ("open", "closed")]


def check() -> None:
    http = sign_in()
    made = http.post("/api/v1/assessments", json={"title": "Deployment check"})
    found = http.get("/api/v1/assessments").json()
    outside = from_another_namespace("frontend:80", "backend:8000")
    kubectl("scale", "deployment/frontend", "-n", "risk-demo", "--replicas=0")
    wait(
        "Undoing a change that is not in Git",
        lambda: kubectl("get", "deployment/frontend", "-n", "risk-demo", "-o", "jsonpath={.status.readyReplicas}", fail=False) == "1",
        5,
    )
    results = {
        "the pages load": http.get("/").is_success,
        "a new assessment is saved in the database": made.is_success
        and any(a["title"] == "Deployment check" for a in found),
        "a request without a sign-in is refused": httpx.get(f"{URL}/api/v1/assessments").status_code == 401,
        "other namespaces reach the web server and not the backend": outside == ["open", "closed"],
    }
    print(f"  From outside: web server {outside[0]}, backend {outside[1]}")
    for name, passed in results.items():
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
    if not all(results.values()):
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--revision", default="main")
    parser.add_argument("--build", metavar="BRANCH")
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    args = parser.parse_args()
    if not shutil.which("docker"):
        sys.exit("Docker is not installed. See https://docs.docker.com/get-started/get-docker/")
    if args.stop:
        run("docker", "rm", "--force", "--volumes", CLUSTER)
        return
    start_cluster()
    install_argo_cd()
    built = build(args.build) if args.build else []
    deploy(args.revision, built + args.set)
    if args.check:
        check()
    print(f"\nReady: {URL}")
    print("Sign in as analyst@example.com with Analyst1234! (works on this computer only)")
    print(f"See what runs:  docker exec {CLUSTER} kubectl get applications,pods -A")


if __name__ == "__main__":
    main()
