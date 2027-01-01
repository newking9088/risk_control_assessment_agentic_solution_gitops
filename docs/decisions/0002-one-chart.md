# Use one chart and one short file per environment

Status: accepted, January 1, 2027.

## Context

A script filled 24 templates from one settings file, and the results were committed. Each setting was repeated in every environment, and a change could miss one.

## Options

| Option | Result |
|---|---|
| Generated files | Every change has two versions: the template and the result |
| A chart for each service | Three copies of almost the same templates |
| **One chart, with short files for the differences** | Chosen |

## Decision

`chart/` holds everything shared. A file in `environments/` holds only what differs, usually fewer than 15 lines.

## Consequences

- A pull request shows the real change.
- All three services move to a version together, which matches how they are released.
