# Use only public images

Status: accepted, January 1, 2027.

## Context

The images came from a private registry. Nobody outside could pull them, so the deployment was never tested, and its ports and health addresses did not match the application.

## Options

| Option | Result |
|---|---|
| A private registry | Needs an account and a pull secret, so a visitor can't try it |
| Build the images here | Tests something other than what was released |
| **The public images that each application release publishes** | Chosen |

## Decision

Every image is on `ghcr.io` or Docker Hub and can be pulled without an account. A check fails if an environment needs a pull secret.

## Consequences

- Anyone can run the whole deployment.
- The application must publish a release before it can be deployed here.
- To use a private copy, set `registry`, and add a pull secret to the chart.
