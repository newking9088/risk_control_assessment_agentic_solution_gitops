# Changelog

Follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). See [Releasing](docs/releasing.md).

## [Unreleased]

## [0.1.0] - 2027-01-01

The first release. It deploys version 0.1.0 of the application.

### Added
- `uv run demo.py` starts a cluster in Docker, and Argo CD deploys the platform to it
- CI deploys every change to a real cluster and uses the application there
- Other namespaces can reach only the web server

### Changed
- All images are public. No registry account or pull secret is needed
- One chart deploys the three services, and each environment has one short file
- Argo CD deploys after a merge. GitHub no longer needs a key to the cluster
- Secrets come from a vault through the External Secrets Operator

### Removed
- The generated files, and the script that made them
- The OpenShift example
