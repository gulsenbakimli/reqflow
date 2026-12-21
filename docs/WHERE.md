# Where to change what

> Placement map for agents. Prefer **extending an existing module**.
> A new top-level module needs the vibe-coder's OK, a FEATURES row, and an update here.

## Decision tree

1. (fill — e.g. **UI pages / copy** → `src/ui/`)
2. (fill — e.g. **HTTP routes, probes, middleware order** → `src/main.*`)
3. **Dependencies** → manifest + lock file in the same change
4. **Container image** → `Dockerfile` (+ `.dockerignore`) next to the service
5. **Tests** → (fill)
6. **Product / business rule text** → `PRODUCT.md` (then the code that enforces it)

## Path map

| Area | Path | Notes |
|------|------|--------|
| App entry | (fill) | |
| HTTP / API routes | (fill) | Probes before auth |
| Config / secrets | environment only | Key names in `docs/ARCHITECTURE.md`; values live in VibeHub service settings, never in git |
| Tests | (fill) | |
| Platform samples | `.vibehub/samples/` | Reference only — not the deployable app |
| Agent maps | `AGENTS.md`, `PRODUCT.md`, `docs/` | Thin indexes — same change-set as code |

## Do not put here

| Temptation | Put it instead in |
|------------|-------------------|
| Uploads, sessions or job state on local disk | a linked component (object storage, Redis, Postgres) |
| Secrets or URLs as constants | environment variables / platform-mounted config |
