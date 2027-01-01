# Let the cluster pull its changes

Status: accepted, January 1, 2027.

## Context

A workflow for each environment signed in to the cluster from GitHub and deployed to it. That puts a key to every cluster in GitHub.

## Options

| Option | Result |
|---|---|
| GitHub deploys to the cluster | GitHub needs a key to it, and the cluster must accept connections |
| **Argo CD in the cluster reads this repository** | Chosen |

## Decision

Nothing outside the cluster has a key to it. The review of a pull request is the approval to deploy, in production too.

## Consequences

- `main` needs a pull request and passing checks, because a merge deploys.
- A change made by hand in the cluster is undone.
- Argo CD may create only the kinds of objects listed in `argocd/project.yaml`, in namespaces that start with `risk-`.
