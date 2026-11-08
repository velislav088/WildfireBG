# ADR-0001: Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-11-08

## Context

The project is built by one maintainer working with two AI coding agents across
sessions. Without a written record, the reasons behind choices are lost, and agents
re-open settled questions or quietly contradict earlier decisions.

## Decision

Every significant decision (stack, contract, process, data source, licence) gets an
ADR in `docs/decisions/`, numbered sequentially and never rewritten. Use the
issue form "Architecture decision (ADR proposal)" to propose one.

## Consequences

- Agents must read `docs/decisions/` before changing a contract.
- Judges can follow the reasoning, which supports the presentation and report.
- Writing an ADR costs a few minutes per decision. That cost is accepted.

## Alternatives considered

- **Wiki pages.** Not versioned with the code, and not visible to agents reading the repo.
- **No record.** Cheapest now, most expensive later.
