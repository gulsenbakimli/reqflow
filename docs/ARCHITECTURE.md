# Architecture

> About 1–2 screens. Fill the snapshot from VibeHub context (`vibehub_get_context` /
> `GET /api/v1/agent/context`) — never guess values. Re-check after platform setting
> changes and note the date you verified.

## Purpose

(fill — one paragraph: what runs, what it stores, what it returns)

## Stack snapshot (code is the source of truth)

- Language / framework: (fill — read from the code, not from platform settings)
- Entry: (fill)
- Listen port: (fill) · probes `GET /healthz`, `GET /readyz`

## VibeHub snapshot (verified: YYYY-MM-DD)

| Field | Value |
|-------|--------|
| Service slug | (fill) |
| Source / Dockerfile | (fill) |
| Branch | `main` |
| Port / probes | (fill) |
| Public web / sign-in | (fill) |
| Linked components | (fill — e.g. postgres → `DATABASE_URL`) |
| Mail / AI gateway | (fill) |

## Env keys (names only — never values)

| Key / prefix | Purpose |
|--------------|---------|
| (fill) | |

## Trust boundaries

(fill — browser → app, app → components, probes; where permissions are enforced)

## Deploy model

- Build and deploy are VibeHub platform operations, separate from local or AI Workspace
  file edits. Builds clone the configured branch from the git remote — commit and push
  first, with the vibe-coder's OK.
