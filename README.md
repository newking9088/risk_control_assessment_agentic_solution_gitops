# Risk and control assessment: GitOps

[![CI](https://github.com/newking9088/risk_control_assessment_agentic_solution_gitops/actions/workflows/ci.yml/badge.svg)](https://github.com/newking9088/risk_control_assessment_agentic_solution_gitops/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

What should run on Kubernetes for the [risk and control assessment platform](https://github.com/newking9088/risk_control_assessment_agentic_solution), written down in Git. Argo CD reads this repository and keeps the cluster the same as it.

![A release publishes three images. A pull request here names the version for an environment. Argo CD in the cluster reads the repository and starts the three services.](docs/diagrams/deployment.svg)

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/) with 4 GB of memory, and [uv](https://docs.astral.sh/uv/getting-started/installation/). You do not need a cluster, a cloud account, or a registry sign-in.

```bash
git clone https://github.com/newking9088/risk_control_assessment_agentic_solution_gitops.git
cd risk_control_assessment_agentic_solution_gitops
uv run demo.py
```

It takes about 5 minutes the first time, and longer if the computer is short of memory. It starts a small Kubernetes cluster in one container and installs Argo CD in it. Argo CD then deploys the platform from this repository on GitHub, with the images that the application publishes. Open http://localhost:3200 and sign in as `analyst@example.com` with `Analyst1234!`.

| Command | What it does |
|---|---|
| `uv run demo.py --check` | Also tests the result. CI runs this |
| `uv run demo.py --revision <branch>` | Deploys another branch or commit |
| `uv run demo.py --build <branch>` | Builds the images from a branch of the application, to try it before a release |
| `uv run demo.py --stop` | Deletes the cluster |

To see Argo CD at work, change something by hand. It puts it back within seconds:

```bash
docker exec risk-gitops-demo kubectl scale deployment/frontend -n risk-demo --replicas=0
docker exec risk-gitops-demo kubectl get pods -n risk-demo --watch
```

## Deploy a version

Change `version` in one file of `environments/`, and merge the pull request. That is the whole deployment. To roll back, revert the change.

| File | Holds |
|---|---|
| `environments/<name>.yaml` | What differs in that environment: version, address, size, and vault |
| `chart/` | Everything the environments share |
| `argocd/` | Which environments exist, and what Argo CD may deploy |
| `demo.py`, `scripts/check.py` | The demo cluster, and the checks that need no cluster |

[Operating](docs/operating.md) covers the first set-up, secrets, and rollbacks.

## Where things live

| Repository | Holds |
|---|---|
| [Application](https://github.com/newking9088/risk_control_assessment_agentic_solution) | The pages, the backend, the sign-in service, and the demo without Kubernetes. Its releases publish the images |
| [Infrastructure](https://github.com/newking9088/risk_control_assessment_agentic_solution_iac) | Terraform for the Azure services that the application uses |
| This repository | The chart and the settings that deploy the application to a cluster |

## Limits

- Only the demo has run. `dev`, `qa`, `stage`, and `prod` have placeholder addresses. CI checks that they are valid, not that they work.
- Updating the database is not automatic. Run the application's SQL files before you deploy a version that needs them.
- The backend runs as one pod, because uploaded files are in one volume. A new version stops it for a few seconds.
- The demo keeps its data in the cluster. `--stop` deletes it.

The [project board](https://github.com/users/newking9088/projects/8) shows what comes next.

## More

[Operating](docs/operating.md) · [Decisions](docs/decisions/README.md) · [Contributing](CONTRIBUTING.md) · [How I run this repository](docs/how-i-work.md) · [Releasing](docs/releasing.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)
