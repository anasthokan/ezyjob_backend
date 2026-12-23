# EzyAI backend integration

The website and desktop app should keep using the same candidate Bearer access token as the other `/api/v1/` endpoints. All routes live under `/api/v1/ezyai/`. Do not use `/api/v1/auth/sessions/`; that endpoint is for login sessions.

`createdAt` and `updatedAt` on session objects are milliseconds since the Unix epoch. Combined state `updatedAt` is an ISO-8601 timestamp.

| Current action | Endpoint |
| --- | --- |
| Load sessions | `GET /api/v1/ezyai/sessions/` |
| Create a session | `POST /api/v1/ezyai/sessions/` |
| Edit a session | `PATCH /api/v1/ezyai/sessions/{id}/` |
| Delete a session | `DELETE /api/v1/ezyai/sessions/{id}/` |
| Set the active session | `POST /api/v1/ezyai/sessions/{id}/activate/` |
| Load sync state (website ↔ desktop) | `GET /api/v1/ezyai/sessions/state/` |
| Import existing local sessions | `POST /api/v1/ezyai/sessions/import/` |
| Append transcript lines | `POST /api/v1/ezyai/sessions/{id}/transcript/` |
| Clear the transcript | `DELETE /api/v1/ezyai/sessions/{id}/transcript/` |
| Save last question, last answer, model, and auto-answer | `PATCH /api/v1/ezyai/sessions/{id}/live/` |
| Read default preferences | `GET /api/v1/ezyai/preferences/` |
| Replace default preferences | `PUT /api/v1/ezyai/preferences/` |
| Parse a job URL (Fetch button) | `POST /api/v1/ezyai/job-link/` |
| Download an uploaded resume | `GET /api/v1/ezyai/sessions/{id}/resume/` |

`{id}` may be the server UUID or the original local `clientId` (`sess_1734770000000`).

On first sign-in after this API ships, the website should `POST /api/v1/ezyai/sessions/import/` with the current `ezyjob_ezyai_sync` localStorage payload, then treat `GET /api/v1/ezyai/sessions/state/` as the source of truth. The desktop app should load the same state endpoint instead of `ezyai-sync.json` / `ezyai_desktop_sessions`.

Import returns the combined state plus `idMap`, a list of `{ "clientId": "sess_...", "id": "<server uuid>" }` objects.
