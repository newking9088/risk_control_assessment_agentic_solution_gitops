# Test on a real cluster in one container

Status: accepted, January 1, 2027.

## Context

Rendering a chart shows that it is valid, not that it works. The old one rendered without errors, and could not have run.

## Options

| Option | Result |
|---|---|
| Only render and validate | Misses wrong ports, users, and addresses |
| A shared test cluster | Costs money and needs an account |
| **k3s in one Docker container** | Chosen: small, and it includes an ingress controller and network rules |

## Decision

`demo.py` starts the cluster, installs Argo CD, and deploys the pushed commit. CI runs the same script, then signs in, saves an assessment, and checks that Argo CD undoes a manual change.

## Consequences

- The demo and the test can't drift apart, because they are the same script.
- The database, Redis, and a stand-in for the model run in the cluster only in the demo.
- The cluster uses Kubernetes 1.34, because later versions do not start on Docker installations with cgroup v1.
