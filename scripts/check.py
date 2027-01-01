# /// script
# requires-python = ">=3.10"
# ///
"""Check the chart and every environment, without a cluster: uv run scripts/check.py

Needs Docker. The tool versions are in .github/scanners/Dockerfile.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = "https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json"


def tool(name: str, *args: str, text: str | None = None) -> str:
    pins = (ROOT / ".github/scanners/Dockerfile").read_text(encoding="utf-8")
    image = re.search(rf"^FROM (\S+) AS {name}$", pins, re.MULTILINE)[1]
    done = subprocess.run(
        ["docker", "run", "--rm", "-i", "-v", f"{ROOT}:/repo:ro", "-w", "/repo", image, *args],
        check=False, input=text, capture_output=True, text=True, encoding="utf-8",
    )  # fmt: skip
    if done.returncode:
        sys.exit(f"{name} failed:\n{done.stdout}{done.stderr}")
    return done.stdout


def main() -> None:
    conform = ["-strict", "-summary", "-schema-location", "default", "-schema-location", SCHEMAS]
    for path in sorted((ROOT / "environments").glob("*.yaml")):
        name, values = path.stem, f"environments/{path.name}"
        tool("helm", "lint", "--strict", "chart", "-f", values)
        manifests = tool("helm", "template", f"risk-{name}", "chart", "-f", values)
        if name != "demo" and re.search(r"demo_only|demo-only|kind: Job", manifests):
            sys.exit(f"{values} turns on parts that are only for the demo")
        if "nexus" in manifests.lower() or "imagePullSecrets" in manifests:
            sys.exit(f"{values} needs a private registry")
        print(f"{name}: {tool('kubeconform', *conform, '-', text=manifests).strip()}")
    argo = "\n---\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "argocd").glob("*.yaml")))
    print(f"argocd: {tool('kubeconform', *conform, '-', text=argo).strip()}")
    listed = set(re.findall(r"- environment: (\w+)", argo))
    files = {p.stem for p in (ROOT / "environments").glob("*.yaml")} - {"demo"}
    if listed != files:
        sys.exit(f"argocd/environments.yaml lists {sorted(listed)}, but environments/ has {sorted(files)}")
    tool("trivy", "config", "--quiet", "--exit-code", "1", "--severity", "HIGH,CRITICAL", "--helm-values", "environments/prod.yaml", "chart")
    print("trivy: no high or critical problems\nAll checks passed.")


if __name__ == "__main__":
    main()
