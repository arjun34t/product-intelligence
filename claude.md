# Engineering rules — Product Intelligence backend

These apply to every change in this repo, not just initial scaffolding.

## Architecture
- Layered: routers (HTTP layer only, no business logic) → services (business
  logic) → repository (data access, hidden behind an interface).
- Repository pattern for storage, even while it's in-memory — swapping to a
  real database later should touch one file, not the routers.
- One router per frontend feature/screen, kept close to self-contained.

## Typing & contracts
- Every request/response is a Pydantic model — never a raw `dict`.
- Field names match the frontend's TypeScript types exactly (same casing,
  don't silently convert snake_case/camelCase).
- If the frontend's types change, update the backend models in the same PR.

## Config & environment
- All config via environment variables (`pydantic-settings`), nothing
  hardcoded. Keep `.env.example` current.
- Toggle between mock and real pipeline logic via a settings flag, never a
  code comment.

## Business logic seams
- Anything not yet implemented is a clearly named function that raises
  `NotImplementedError`, with a comment on what belongs there.
- Nothing outside that seam should need to change when the real logic is
  filled in later.

## Runtime & errors
- Async throughout — I/O-bound calls (LLM APIs) must not block.
- Consistent error handling via shared exception handlers, not ad hoc
  `try/except` per route.
- API routes are versioned under `/api/v1`.
- CORS configured for the local frontend dev server.

## Testing & verification
- Every endpoint gets at least a smoke test using `TestClient`.
- Run the code and the test suite yourself before considering any task
  done — never hand back code you haven't executed.

## Working with me
- Explain architecture decisions briefly before generating code, especially
  anywhere you're deviating from these rules or making a judgment call I
  didn't specify.
- If a reference project is mentioned, audit and classify it (reusable
  infra / leave-behind domain code / valuable core logic / dead weight)
  before reusing anything from it — don't port its routes or schemas
  wholesale.
