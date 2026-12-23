"""Generate Postman Collection v2.1 JSON files for the EzyJob API contract."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
OUT_DIR = Path(__file__).resolve().parent

TOKEN_CAPTURE_SCRIPT = [
    "const json = pm.response.json();",
    "const data = json.data || json;",
    "const access = data.accessToken || data.access;",
    "const refresh = data.refreshToken || data.refresh;",
    "if (access) { pm.environment.set('accessToken', access); }",
    "if (refresh) { pm.environment.set('refreshToken', refresh); }",
    "if (data.user && data.user.publicId) { pm.environment.set('userId', data.user.publicId); }",
    "if (data.publicId) { pm.environment.set('userId', data.publicId); }",
]

SAVE_ID_SCRIPT = [
    "const json = pm.response.json();",
    "const data = json.data || {};",
    "const record = Array.isArray(data) ? data[0] : data;",
    "if (record && record.publicId) {",
    "  const key = pm.variables.get('_saveIdTo');",
    "  if (key) { pm.environment.set(key, record.publicId); }",
    "}",
]

SAVE_NESTED_ID_SCRIPT = [
    "const json = pm.response.json();",
    "const data = json.data || {};",
    "const key = pm.variables.get('_saveIdTo');",
    "const field = pm.variables.get('_saveIdField') || 'publicId';",
    "let value = null;",
    "if (key && data) {",
    "  if (data[field]) { value = data[field]; }",
    "  else if (data.employer && data.employer[field]) { value = data.employer[field]; }",
    "  else if (Array.isArray(data) && data[0] && data[0][field]) { value = data[0][field]; }",
    "  else if (data.id) { value = data.id; }",
    "  else if (data.code) { value = data.code; }",
    "  if (value) { pm.environment.set(key, value); }",
    "}",
]


def uid() -> str:
    return str(uuid4())


def header(json_body: bool = True, idempotent: bool = False) -> list[dict]:
    items = [
        {"key": "Accept", "value": "application/json", "type": "text"},
        {"key": "X-Request-ID", "value": "{{$guid}}", "type": "text"},
    ]
    if json_body:
        items.insert(0, {"key": "Content-Type", "value": "application/json", "type": "text"})
    if idempotent:
        items.append({"key": "Idempotency-Key", "value": "{{$guid}}", "type": "text"})
    return items


def url(path: str, query: list[tuple[str, str]] | None = None) -> dict:
    raw = "{{baseUrl}}" + path
    path_parts = [part for part in path.split("/") if part != ""]
    if path.endswith("/"):
        path_parts.append("")
    payload: dict = {
        "raw": raw,
        "host": ["{{baseUrl}}"],
        "path": path_parts,
    }
    if query:
        payload["query"] = [
            {"key": key, "value": value, "disabled": False} for key, value in query
        ]
        payload["raw"] = raw + "?" + "&".join(f"{k}={v}" for k, v in query)
    return payload


def request(
    *,
    name: str,
    method: str,
    path: str,
    description: str = "",
    body: dict | None = None,
    formdata: list[dict] | None = None,
    query: list[tuple[str, str]] | None = None,
    public: bool = False,
    idempotent: bool = False,
    tests: list[str] | None = None,
    save_id_to: str | None = None,
    save_id_field: str | None = None,
) -> dict:
    req: dict = {
        "method": method,
        "header": header(
            json_body=body is not None,
            idempotent=idempotent,
        ),
        "url": url(path, query),
        "description": description,
    }
    if public:
        req["auth"] = {"type": "noauth"}
    if body is not None:
        req["body"] = {
            "mode": "raw",
            "raw": json.dumps(body, indent=2),
            "options": {"raw": {"language": "json"}},
        }
    if formdata is not None:
        req["header"] = header(json_body=False, idempotent=idempotent)
        req["body"] = {"mode": "formdata", "formdata": formdata}

    item: dict = {"name": name, "request": req, "response": []}
    events = []
    if tests or save_id_to:
        exec_lines = []
        if save_id_to:
            exec_lines.append(f"pm.variables.set('_saveIdTo', '{save_id_to}');")
            if save_id_field:
                exec_lines.append(
                    f"pm.variables.set('_saveIdField', '{save_id_field}');"
                )
                exec_lines.extend(SAVE_NESTED_ID_SCRIPT)
            else:
                exec_lines.extend(SAVE_ID_SCRIPT)
        if tests:
            exec_lines.extend(tests)
        events.append(
            {
                "listen": "test",
                "script": {"type": "text/javascript", "exec": exec_lines},
            }
        )
    if events:
        item["event"] = events
    return item


def folder(name: str, description: str, items: list[dict]) -> dict:
    return {"name": name, "description": description, "item": items}


def collection(name: str, description: str, items: list[dict], public_only: bool = False) -> dict:
    payload = {
        "info": {
            "_postman_id": uid(),
            "name": name,
            "description": description,
            "schema": SCHEMA,
        },
        "item": items,
        "auth": {"type": "noauth"}
        if public_only
        else {
            "type": "bearer",
            "bearer": [{"key": "token", "value": "{{accessToken}}", "type": "string"}],
        },
        "event": [
            {
                "listen": "prerequest",
                "script": {
                    "type": "text/javascript",
                    "exec": [
                        "pm.request.headers.upsert({key: 'Accept', value: 'application/json'});",
                        "if (!pm.request.headers.has('X-Request-ID')) {",
                        "  pm.request.headers.upsert({key: 'X-Request-ID', value: pm.variables.replaceIn('{{$guid}}')});",
                        "}",
                    ],
                },
            }
        ],
        "variable": [
            {"key": "baseUrl", "value": "{{baseUrl}}"},
        ],
    }
    return payload


def env_value(key: str, value: str, description: str = "") -> dict:
    return {
        "key": key,
        "value": value,
        "enabled": True,
        "type": "default" if key not in {"password", "accessToken", "refreshToken"} else "secret",
        "description": description,
    }


def build_modules() -> dict[str, dict]:
    health = folder(
        "Health & Meta",
        "Unversioned health checks plus API docs. Phase 1 endpoints are live.",
        [
            request(
                name="Liveness",
                method="GET",
                path="/health/",
                description="Process liveness. Implemented in Phase 1.",
                public=True,
            ),
            request(
                name="Readiness",
                method="GET",
                path="/health/ready/",
                description="Database readiness. Implemented in Phase 1.",
                public=True,
            ),
            request(
                name="API v1 root",
                method="GET",
                path="/api/v1/",
                description="Version metadata. Implemented in Phase 1.",
                public=True,
            ),
            request(
                name="OpenAPI schema",
                method="GET",
                path="/api/schema/",
                description="drf-spectacular schema. Implemented in Phase 1.",
                public=True,
            ),
            request(
                name="Swagger UI",
                method="GET",
                path="/api/docs/",
                description="Swagger documentation. Implemented in Phase 1.",
                public=True,
            ),
            request(
                name="ReDoc",
                method="GET",
                path="/api/redoc/",
                description="ReDoc documentation. Implemented in Phase 1.",
                public=True,
            ),
        ],
    )

    auth = folder(
        "Authentication",
        "Email JWT auth, Google auth, password flows, sessions. Phase 2.",
        [
            request(
                name="Register",
                method="POST",
                path="/api/v1/auth/register/",
                public=True,
                description="Create an account. Never send isStaff/isSuperuser.",
                body={
                    "email": "{{email}}",
                    "password": "{{password}}",
                    "firstName": "Alex",
                    "lastName": "Candidate",
                },
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="Login",
                method="POST",
                path="/api/v1/auth/login/",
                public=True,
                description="Authenticate with email. Saves accessToken and refreshToken.",
                body={"email": "{{email}}", "password": "{{password}}"},
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="Google login",
                method="POST",
                path="/api/v1/auth/google/",
                public=True,
                body={"idToken": "{{googleIdToken}}"},
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="Refresh token",
                method="POST",
                path="/api/v1/auth/token/refresh/",
                public=True,
                body={"refresh": "{{refreshToken}}"},
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="Logout",
                method="POST",
                path="/api/v1/auth/logout/",
                body={"refresh": "{{refreshToken}}"},
            ),
            request(
                name="Logout all sessions",
                method="POST",
                path="/api/v1/auth/logout-all/",
            ),
            request(
                name="Forgot password",
                method="POST",
                path="/api/v1/auth/forgot-password/",
                public=True,
                body={"email": "{{email}}"},
            ),
            request(
                name="Reset password",
                method="POST",
                path="/api/v1/auth/reset-password/",
                public=True,
                body={
                    "token": "{{passwordResetToken}}",
                    "email": "{{email}}",
                    "newPassword": "{{password}}",
                },
            ),
            request(
                name="Change password",
                method="POST",
                path="/api/v1/auth/change-password/",
                body={
                    "currentPassword": "{{password}}",
                    "newPassword": "NewStrongPass123!",
                },
            ),
            request(
                name="Verify email",
                method="POST",
                path="/api/v1/auth/verify-email/",
                public=True,
                body={"token": "{{emailVerificationToken}}"},
            ),
            request(
                name="Resend verification",
                method="POST",
                path="/api/v1/auth/resend-verification/",
                public=True,
                body={"email": "{{email}}"},
            ),
            request(name="Current user", method="GET", path="/api/v1/auth/me/"),
            request(name="List sessions", method="GET", path="/api/v1/auth/sessions/"),
            request(
                name="Revoke session",
                method="DELETE",
                path="/api/v1/auth/sessions/{{sessionId}}/",
            ),
            request(
                name="Revoke other sessions",
                method="POST",
                path="/api/v1/auth/sessions/revoke-others/",
            ),
        ],
    )

    profile = folder(
        "Profile",
        "Candidate profile, preferences, experience, education, skills. Phase 3.",
        [
            request(name="Get profile", method="GET", path="/api/v1/profile/"),
            request(
                name="Update profile",
                method="PATCH",
                path="/api/v1/profile/",
                body={
                    "firstName": "Alex",
                    "lastName": "Candidate",
                    "phone": "+1-415-555-0100",
                    "headline": "Backend engineer seeking US roles",
                    "professionalSummary": "Django and Python engineer with 6 years of experience.",
                    "linkedinUrl": "https://www.linkedin.com/in/example",
                    "jobSearchStatus": "ACTIVELY_LOOKING",
                    "workAuthorizationId": "{{workAuthorizationId}}",
                    "recruiterVisible": True,
                    "location": {
                        "countryId": "{{countryId}}",
                        "regionId": "{{regionId}}",
                        "city": "San Francisco",
                    },
                },
            ),
            request(
                name="Upload avatar",
                method="POST",
                path="/api/v1/profile/avatar/",
                formdata=[
                    {
                        "key": "file",
                        "type": "file",
                        "src": "",
                        "description": "Select an image file in Postman.",
                    }
                ],
            ),
            request(name="Delete avatar", method="DELETE", path="/api/v1/profile/avatar/"),
            request(
                name="Set avatar preset",
                method="POST",
                path="/api/v1/profile/avatar/preset/",
                body={"presetId": "preset-01"},
            ),
            request(name="Profile strength", method="GET", path="/api/v1/profile/strength/"),
            request(name="Get preferences", method="GET", path="/api/v1/profile/preferences/"),
            request(
                name="Update preferences",
                method="PATCH",
                path="/api/v1/profile/preferences/",
                body={
                    "minimumSalary": 140000,
                    "targetSalary": 180000,
                    "currency": "USD",
                    "workModelIds": ["{{workModelId}}"],
                    "preferredLocationIds": ["{{regionId}}"],
                    "targetExperienceLevelId": "{{experienceLevelId}}",
                    "needsSponsorship": True,
                    "weeklyApplicationTarget": 15,
                    "dailyJobAlerts": True,
                },
            ),
            request(name="List experiences", method="GET", path="/api/v1/profile/experiences/"),
            request(
                name="Create experience",
                method="POST",
                path="/api/v1/profile/experiences/",
                save_id_to="experienceId",
                body={
                    "title": "Senior Backend Engineer",
                    "companyName": "Example Corp",
                    "location": "San Francisco, CA",
                    "workModelId": "{{workModelId}}",
                    "startDate": "2021-03-01",
                    "endDate": None,
                    "isCurrent": True,
                    "description": "Built APIs and data pipelines.",
                },
            ),
            request(
                name="Get experience",
                method="GET",
                path="/api/v1/profile/experiences/{{experienceId}}/",
            ),
            request(
                name="Update experience",
                method="PATCH",
                path="/api/v1/profile/experiences/{{experienceId}}/",
                body={"title": "Staff Backend Engineer"},
            ),
            request(
                name="Delete experience",
                method="DELETE",
                path="/api/v1/profile/experiences/{{experienceId}}/",
            ),
            request(name="List educations", method="GET", path="/api/v1/profile/educations/"),
            request(
                name="Create education",
                method="POST",
                path="/api/v1/profile/educations/",
                save_id_to="educationId",
                body={
                    "school": "Example University",
                    "degree": "M.S.",
                    "fieldOfStudy": "Computer Science",
                    "startDate": "2016-08-01",
                    "endDate": "2018-05-15",
                    "grade": "3.8",
                },
            ),
            request(
                name="Get education",
                method="GET",
                path="/api/v1/profile/educations/{{educationId}}/",
            ),
            request(
                name="Update education",
                method="PATCH",
                path="/api/v1/profile/educations/{{educationId}}/",
                body={"fieldOfStudy": "Software Engineering"},
            ),
            request(
                name="Delete education",
                method="DELETE",
                path="/api/v1/profile/educations/{{educationId}}/",
            ),
            request(name="List skills", method="GET", path="/api/v1/profile/skills/"),
            request(
                name="Add skill",
                method="POST",
                path="/api/v1/profile/skills/",
                body={"skillId": "{{skillId}}", "proficiency": "ADVANCED"},
            ),
            request(
                name="Remove skill",
                method="DELETE",
                path="/api/v1/profile/skills/{{skillId}}/",
            ),
        ],
    )

    onboarding = folder(
        "Onboarding",
        "Resumable three-step onboarding. Phase 3.",
        [
            request(name="Get onboarding progress", method="GET", path="/api/v1/onboarding/"),
            request(
                name="Save career goals",
                method="PATCH",
                path="/api/v1/onboarding/career-goals/",
                body={
                    "targetRoleIds": ["{{targetRoleId}}"],
                    "targetRoles": ["Backend Engineer", "Platform Engineer"],
                    "yearsOfExperience": 6,
                    "workAuthorizationId": "{{workAuthorizationId}}",
                },
            ),
            request(
                name="Save job preferences",
                method="PATCH",
                path="/api/v1/onboarding/job-preferences/",
                body={
                    "countryId": "{{countryId}}",
                    "regionIds": ["{{regionId}}"],
                    "workModelIds": ["{{workModelId}}"],
                    "jobTypeIds": ["{{jobTypeId}}"],
                    "needsSponsorship": True,
                    "minimumSalary": 140000,
                    "currency": "USD",
                },
            ),
            request(
                name="Upload onboarding resume",
                method="POST",
                path="/api/v1/onboarding/resume/",
                formdata=[
                    {"key": "file", "type": "file", "src": ""},
                    {"key": "setAsDefault", "type": "text", "value": "true"},
                ],
            ),
            request(
                name="Save application target",
                method="PATCH",
                path="/api/v1/onboarding/application-target/",
                body={"weeklyApplicationTarget": 15},
            ),
            request(
                name="Complete onboarding",
                method="POST",
                path="/api/v1/onboarding/complete/",
            ),
        ],
    )

    lookups = folder(
        "Lookups",
        "Cached master data. Phase 3.",
        [
            request(
                name="All lookups",
                method="GET",
                path="/api/v1/lookups/",
                public=True,
            ),
            request(
                name="Countries",
                method="GET",
                path="/api/v1/lookups/countries/",
                public=True,
            ),
            request(
                name="Country regions",
                method="GET",
                path="/api/v1/lookups/countries/{{countryId}}/regions/",
                public=True,
            ),
            request(
                name="Search skills",
                method="GET",
                path="/api/v1/lookups/skills/",
                public=True,
                query=[("search", "python")],
            ),
        ],
    )

    jobs = folder(
        "Jobs",
        "Discovery, filters, bookmarks, company sponsorship. Phases 4 and 8.",
        [
            request(
                name="Search jobs",
                method="GET",
                path="/api/v1/jobs/",
                query=[
                    ("search", "python backend"),
                    ("country", "{{countryId}}"),
                    ("regions", "{{regionId}}"),
                    ("workModels", "{{workModelId}}"),
                    ("jobTypes", "{{jobTypeId}}"),
                    ("experienceLevels", "{{experienceLevelId}}"),
                    ("h1b", "true"),
                    ("clearance", "false"),
                    ("minYears", "3"),
                    ("maxYears", "8"),
                    ("minimumSalary", "140000"),
                    ("postedWithin", "7d"),
                    ("sort", "newest"),
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
            ),
            request(name="Recommended jobs", method="GET", path="/api/v1/jobs/recommended/"),
            request(name="List bookmarks", method="GET", path="/api/v1/jobs/bookmarks/"),
            request(name="Get job", method="GET", path="/api/v1/jobs/{{jobId}}/"),
            request(name="Similar jobs", method="GET", path="/api/v1/jobs/{{jobId}}/similar/"),
            request(name="Record job view", method="POST", path="/api/v1/jobs/{{jobId}}/view/"),
            request(name="Bookmark job", method="POST", path="/api/v1/jobs/{{jobId}}/bookmark/"),
            request(
                name="Remove bookmark",
                method="DELETE",
                path="/api/v1/jobs/{{jobId}}/bookmark/",
            ),
            request(
                name="Apply from job",
                method="POST",
                path="/api/v1/jobs/{{jobId}}/applications/",
                idempotent=True,
                save_id_to="applicationId",
                body={"resumeId": "{{documentId}}", "coverLetterId": "{{templateId}}"},
            ),
            request(
                name="Search companies",
                method="GET",
                path="/api/v1/companies/search/",
                query=[("query", "Google")],
            ),
            request(
                name="Company sponsorship",
                method="GET",
                path="/api/v1/companies/{{companyId}}/sponsorship/",
            ),
        ],
    )

    saved_searches = folder(
        "Saved Searches",
        "Persisted job filters and alert frequency. Phase 4.",
        [
            request(name="List saved searches", method="GET", path="/api/v1/saved-searches/"),
            request(
                name="Create saved search",
                method="POST",
                path="/api/v1/saved-searches/",
                save_id_to="savedSearchId",
                body={
                    "name": "Remote Python H-1B",
                    "keywords": "python django",
                    "countryIds": ["{{countryId}}"],
                    "regionIds": ["{{regionId}}"],
                    "workModelIds": ["{{workModelId}}"],
                    "jobTypeIds": ["{{jobTypeId}}"],
                    "experienceLevelIds": ["{{experienceLevelId}}"],
                    "minimumSalary": 140000,
                    "h1b": True,
                    "clearance": False,
                    "minYears": 3,
                    "maxYears": 10,
                    "alertsEnabled": True,
                    "alertFrequency": "DAILY",
                },
            ),
            request(
                name="Get saved search",
                method="GET",
                path="/api/v1/saved-searches/{{savedSearchId}}/",
            ),
            request(
                name="Update saved search",
                method="PATCH",
                path="/api/v1/saved-searches/{{savedSearchId}}/",
                body={"name": "Remote Python H-1B updated"},
            ),
            request(
                name="Delete saved search",
                method="DELETE",
                path="/api/v1/saved-searches/{{savedSearchId}}/",
            ),
            request(
                name="Run saved search",
                method="POST",
                path="/api/v1/saved-searches/{{savedSearchId}}/run/",
            ),
            request(
                name="Update saved search alert",
                method="PATCH",
                path="/api/v1/saved-searches/{{savedSearchId}}/alert/",
                body={"alertsEnabled": True, "alertFrequency": "WEEKLY"},
            ),
        ],
    )

    recommendations = folder(
        "Recommendations",
        "Scored job recommendations. Refresh is a Celery task. Phase 11.",
        [
            request(
                name="List recommended jobs",
                method="GET",
                path="/api/v1/recommendations/jobs/",
            ),
            request(
                name="Refresh recommendations",
                method="POST",
                path="/api/v1/recommendations/refresh/",
            ),
        ],
    )

    applications = folder(
        "Applications",
        "Tracker, Kanban, notes, contacts, interviews, documents, stats. Phase 5.",
        [
            request(
                name="List applications",
                method="GET",
                path="/api/v1/applications/",
                query=[
                    ("search", "acme"),
                    ("status", "APPLIED"),
                    ("jobType", "{{jobTypeId}}"),
                    ("dateFrom", "2026-01-01"),
                    ("dateTo", "2026-12-31"),
                    ("sort", "newest"),
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
            ),
            request(name="Kanban board", method="GET", path="/api/v1/applications/kanban/"),
            request(name="Application stats", method="GET", path="/api/v1/applications/stats/"),
            request(
                name="Pipeline stats",
                method="GET",
                path="/api/v1/applications/pipeline-stats/",
            ),
            request(
                name="Create application",
                method="POST",
                path="/api/v1/applications/",
                idempotent=True,
                save_id_to="applicationId",
                body={
                    "jobId": None,
                    "role": "Backend Engineer",
                    "companyName": "Acme Inc",
                    "url": "https://jobs.example.com/backend",
                    "jobTypeId": "{{jobTypeId}}",
                    "workModelId": "{{workModelId}}",
                    "location": "Remote, United States",
                    "compensation": "160000 USD",
                    "statusCode": "APPLIED",
                    "appliedOn": "2026-09-15",
                    "followUpOn": "2026-09-22",
                    "deadlineOn": "2026-09-30",
                    "resumeId": "{{documentId}}",
                },
            ),
            request(
                name="Bulk update status",
                method="POST",
                path="/api/v1/applications/bulk-status/",
                body={
                    "applicationIds": ["{{applicationId}}"],
                    "statusCode": "INTERVIEWING",
                },
            ),
            request(
                name="Get application",
                method="GET",
                path="/api/v1/applications/{{applicationId}}/",
            ),
            request(
                name="Update application",
                method="PATCH",
                path="/api/v1/applications/{{applicationId}}/",
                body={"followUpOn": "2026-09-25", "notes": "Reached recruiter on LinkedIn."},
            ),
            request(
                name="Delete application",
                method="DELETE",
                path="/api/v1/applications/{{applicationId}}/",
            ),
            request(
                name="Change status",
                method="PATCH",
                path="/api/v1/applications/{{applicationId}}/status/",
                body={"statusCode": "INTERVIEWING", "note": "Phone screen scheduled."},
            ),
            request(
                name="Status history",
                method="GET",
                path="/api/v1/applications/{{applicationId}}/status-history/",
            ),
            request(
                name="List notes",
                method="GET",
                path="/api/v1/applications/{{applicationId}}/notes/",
            ),
            request(
                name="Create note",
                method="POST",
                path="/api/v1/applications/{{applicationId}}/notes/",
                save_id_to="noteId",
                body={"body": "Recruiter asked for availability next week."},
            ),
            request(
                name="Update note",
                method="PATCH",
                path="/api/v1/applications/{{applicationId}}/notes/{{noteId}}/",
                body={"body": "Updated note after the call."},
            ),
            request(
                name="Delete note",
                method="DELETE",
                path="/api/v1/applications/{{applicationId}}/notes/{{noteId}}/",
            ),
            request(
                name="List contacts",
                method="GET",
                path="/api/v1/applications/{{applicationId}}/contacts/",
            ),
            request(
                name="Create contact",
                method="POST",
                path="/api/v1/applications/{{applicationId}}/contacts/",
                save_id_to="contactId",
                body={
                    "type": "RECRUITER",
                    "name": "Jordan Lee",
                    "email": "jordan@example.com",
                    "phone": "+1-415-555-0199",
                    "company": "Acme Inc",
                    "linkedinUrl": "https://www.linkedin.com/in/jordanlee",
                    "notes": "Primary recruiter",
                },
            ),
            request(
                name="Update contact",
                method="PATCH",
                path="/api/v1/applications/{{applicationId}}/contacts/{{contactId}}/",
                body={"phone": "+1-415-555-0111"},
            ),
            request(
                name="Delete contact",
                method="DELETE",
                path="/api/v1/applications/{{applicationId}}/contacts/{{contactId}}/",
            ),
            request(
                name="List interviews",
                method="GET",
                path="/api/v1/applications/{{applicationId}}/interviews/",
            ),
            request(
                name="Create interview",
                method="POST",
                path="/api/v1/applications/{{applicationId}}/interviews/",
                save_id_to="interviewId",
                body={
                    "roundNumber": 1,
                    "roundName": "Recruiter screen",
                    "type": "PHONE_SCREEN",
                    "startsAt": "2026-09-20T16:00:00Z",
                    "endsAt": "2026-09-20T16:30:00Z",
                    "timezone": "America/Los_Angeles",
                    "meetingUrl": "https://meet.example.com/abc",
                    "interviewerName": "Jordan Lee",
                    "status": "SCHEDULED",
                    "notes": "",
                },
            ),
            request(name="Get interview", method="GET", path="/api/v1/interviews/{{interviewId}}/"),
            request(
                name="Update interview",
                method="PATCH",
                path="/api/v1/interviews/{{interviewId}}/",
                body={"status": "COMPLETED"},
            ),
            request(
                name="Delete interview",
                method="DELETE",
                path="/api/v1/interviews/{{interviewId}}/",
            ),
            request(
                name="List application documents",
                method="GET",
                path="/api/v1/applications/{{applicationId}}/documents/",
            ),
            request(
                name="Attach application document",
                method="POST",
                path="/api/v1/applications/{{applicationId}}/documents/",
                body={
                    "documentId": "{{documentId}}",
                    "usageType": "RESUME",
                },
            ),
            request(
                name="Detach application document",
                method="DELETE",
                path="/api/v1/applications/{{applicationId}}/documents/{{applicationDocumentId}}/",
            ),
        ],
    )

    documents = folder(
        "Documents",
        "Resumes and supporting files. Max 10 MB. Phase 6.",
        [
            request(
                name="List documents",
                method="GET",
                path="/api/v1/documents/",
                query=[
                    ("search", "resume"),
                    ("documentType", "resume"),
                    ("uploaded", "true"),
                    ("pdf", "true"),
                    ("default", "true"),
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
            ),
            request(
                name="Upload document",
                method="POST",
                path="/api/v1/documents/",
                save_id_to="documentId",
                formdata=[
                    {"key": "file", "type": "file", "src": ""},
                    {"key": "documentType", "type": "text", "value": "resume"},
                    {"key": "name", "type": "text", "value": "Alex Candidate Resume"},
                    {"key": "setAsDefault", "type": "text", "value": "true"},
                ],
            ),
            request(
                name="Bulk delete documents",
                method="POST",
                path="/api/v1/documents/bulk-delete/",
                body={"documentIds": ["{{documentId}}"]},
            ),
            request(name="Get document", method="GET", path="/api/v1/documents/{{documentId}}/"),
            request(
                name="Update document",
                method="PATCH",
                path="/api/v1/documents/{{documentId}}/",
                body={"name": "Alex Candidate Resume 2026"},
            ),
            request(
                name="Delete document",
                method="DELETE",
                path="/api/v1/documents/{{documentId}}/",
            ),
            request(
                name="Replace document file",
                method="POST",
                path="/api/v1/documents/{{documentId}}/replace/",
                formdata=[{"key": "file", "type": "file", "src": ""}],
            ),
            request(
                name="Duplicate document",
                method="POST",
                path="/api/v1/documents/{{documentId}}/duplicate/",
            ),
            request(
                name="Set default document",
                method="POST",
                path="/api/v1/documents/{{documentId}}/set-default/",
            ),
            request(
                name="Document versions",
                method="GET",
                path="/api/v1/documents/{{documentId}}/versions/",
            ),
            request(
                name="Download document",
                method="GET",
                path="/api/v1/documents/{{documentId}}/download/",
            ),
        ],
    )

    templates = folder(
        "Cover Letter Templates",
        "Reusable templates and safe placeholder rendering. Phase 6.",
        [
            request(
                name="List templates",
                method="GET",
                path="/api/v1/cover-letter-templates/",
            ),
            request(
                name="Create template",
                method="POST",
                path="/api/v1/cover-letter-templates/",
                save_id_to="templateId",
                body={
                    "name": "Standard backend template",
                    "body": (
                        "Dear [Hiring Manager Name],\n\nI am applying for the "
                        "[Job Title] role at [Company Name]. I have "
                        "[Years of Experience] years of experience with [Key Technical Skill]."
                    ),
                    "setAsDefault": True,
                },
            ),
            request(
                name="Get template",
                method="GET",
                path="/api/v1/cover-letter-templates/{{templateId}}/",
            ),
            request(
                name="Update template",
                method="PATCH",
                path="/api/v1/cover-letter-templates/{{templateId}}/",
                body={"name": "Standard backend template v2"},
            ),
            request(
                name="Delete template",
                method="DELETE",
                path="/api/v1/cover-letter-templates/{{templateId}}/",
            ),
            request(
                name="Render template",
                method="POST",
                path="/api/v1/cover-letter-templates/{{templateId}}/render/",
                body={
                    "hiringManagerName": "Jordan Lee",
                    "companyName": "Acme Inc",
                    "jobTitle": "Backend Engineer",
                    "yearsOfExperience": "6",
                    "keyTechnicalSkill": "Django",
                },
            ),
            request(
                name="Set default template",
                method="POST",
                path="/api/v1/cover-letter-templates/{{templateId}}/set-default/",
            ),
        ],
    )

    tools = folder(
        "Tools",
        "ATS analysis, conversion, H-1B check, autofill. Phase 8.",
        [
            request(
                name="Queue ATS analysis",
                method="POST",
                path="/api/v1/tools/ats-analysis/",
                body={
                    "documentId": "{{documentId}}",
                    "jobId": "{{jobId}}",
                    "jobTitle": "Backend Engineer",
                    "jobDescription": "Python, Django, MySQL, AWS.",
                },
                save_id_to="atsAnalysisId",
            ),
            request(name="List ATS analyses", method="GET", path="/api/v1/tools/ats-analysis/"),
            request(
                name="Get ATS analysis",
                method="GET",
                path="/api/v1/tools/ats-analysis/{{atsAnalysisId}}/",
            ),
            request(
                name="Queue conversion",
                method="POST",
                path="/api/v1/tools/conversions/",
                save_id_to="conversionId",
                body={
                    "documentId": "{{documentId}}",
                    "conversionType": "PDF_TO_DOCX",
                },
            ),
            request(
                name="Get conversion",
                method="GET",
                path="/api/v1/tools/conversions/{{conversionId}}/",
            ),
            request(
                name="Download conversion",
                method="GET",
                path="/api/v1/tools/conversions/{{conversionId}}/download/",
            ),
            request(
                name="Sponsorship check",
                method="POST",
                path="/api/v1/tools/sponsorship-check/",
                body={"query": "Google", "companyId": "{{companyId}}"},
            ),
            request(
                name="Autofill profile",
                method="GET",
                path="/api/v1/tools/autofill-profile/",
            ),
        ],
    )

    notifications = folder(
        "Notifications",
        "In-app notifications and preferences. Phase 7.",
        [
            request(
                name="List notifications",
                method="GET",
                path="/api/v1/notifications/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="Unread count",
                method="GET",
                path="/api/v1/notifications/unread-count/",
            ),
            request(
                name="Mark all read",
                method="POST",
                path="/api/v1/notifications/read-all/",
            ),
            request(
                name="Clear read notifications",
                method="DELETE",
                path="/api/v1/notifications/clear-read/",
            ),
            request(
                name="Mark notification read",
                method="PATCH",
                path="/api/v1/notifications/{{notificationId}}/read/",
            ),
            request(
                name="Delete notification",
                method="DELETE",
                path="/api/v1/notifications/{{notificationId}}/",
            ),
            request(
                name="Get notification preferences",
                method="GET",
                path="/api/v1/notification-preferences/",
            ),
            request(
                name="Update notification preferences",
                method="PATCH",
                path="/api/v1/notification-preferences/",
                body={
                    "emailEnabled": True,
                    "pushEnabled": False,
                    "types": {
                        "INTERVIEW": True,
                        "JOB_MATCH": True,
                        "APPLICATION": True,
                        "OFFER": True,
                        "DOCUMENT": True,
                        "REMINDER": True,
                        "SYSTEM": True,
                    },
                },
            ),
        ],
    )

    reminders = folder(
        "Reminders",
        "Follow-ups, interviews, deadlines. Phase 7.",
        [
            request(name="List reminders", method="GET", path="/api/v1/reminders/"),
            request(
                name="Create reminder",
                method="POST",
                path="/api/v1/reminders/",
                save_id_to="reminderId",
                body={
                    "type": "FOLLOW_UP",
                    "applicationId": "{{applicationId}}",
                    "jobId": "{{jobId}}",
                    "interviewId": None,
                    "title": "Follow up with recruiter",
                    "description": "Send a short thank-you and availability.",
                    "scheduledAt": "2026-09-22T16:00:00Z",
                    "timezone": "America/Los_Angeles",
                    "deliveryChannel": "EMAIL",
                    "recurrenceRule": None,
                },
            ),
            request(name="Get reminder", method="GET", path="/api/v1/reminders/{{reminderId}}/"),
            request(
                name="Update reminder",
                method="PATCH",
                path="/api/v1/reminders/{{reminderId}}/",
                body={"title": "Follow up with hiring manager"},
            ),
            request(
                name="Delete reminder",
                method="DELETE",
                path="/api/v1/reminders/{{reminderId}}/",
            ),
            request(
                name="Complete reminder",
                method="POST",
                path="/api/v1/reminders/{{reminderId}}/complete/",
            ),
            request(
                name="Snooze reminder",
                method="POST",
                path="/api/v1/reminders/{{reminderId}}/snooze/",
                body={"until": "2026-09-23T16:00:00Z"},
            ),
        ],
    )

    calendar = folder(
        "Calendar",
        "Google and Microsoft calendar connections. Tokens never returned. Phase 9.",
        [
            request(
                name="List connections",
                method="GET",
                path="/api/v1/calendar/connections/",
            ),
            request(
                name="Google connect",
                method="POST",
                path="/api/v1/calendar/google/connect/",
                body={"redirectUri": "{{calendarRedirectUri}}"},
            ),
            request(
                name="Google callback",
                method="GET",
                path="/api/v1/calendar/google/callback/",
                public=True,
                query=[("code", "{{oauthCode}}"), ("state", "{{oauthState}}")],
            ),
            request(
                name="Microsoft connect",
                method="POST",
                path="/api/v1/calendar/microsoft/connect/",
                body={"redirectUri": "{{calendarRedirectUri}}"},
            ),
            request(
                name="Microsoft callback",
                method="GET",
                path="/api/v1/calendar/microsoft/callback/",
                public=True,
                query=[("code", "{{oauthCode}}"), ("state", "{{oauthState}}")],
            ),
            request(
                name="Disconnect calendar",
                method="DELETE",
                path="/api/v1/calendar/connections/{{calendarConnectionId}}/",
            ),
            request(name="Sync calendar", method="POST", path="/api/v1/calendar/sync/"),
            request(name="Upcoming events", method="GET", path="/api/v1/calendar/upcoming/"),
        ],
    )

    compensation = folder(
        "Offers & Compensation",
        "Offers, components, comparison, benchmarks. Phase 9.",
        [
            request(name="List offers", method="GET", path="/api/v1/offers/"),
            request(
                name="Create offer",
                method="POST",
                path="/api/v1/offers/",
                save_id_to="offerId",
                body={
                    "applicationId": "{{applicationId}}",
                    "companyName": "Acme Inc",
                    "role": "Backend Engineer",
                    "currency": "USD",
                    "baseSalary": 165000,
                    "offerDate": "2026-10-01",
                    "expirationDate": "2026-10-15",
                    "notes": "Initial verbal offer",
                    "status": "RECEIVED",
                },
            ),
            request(
                name="Compare offers",
                method="POST",
                path="/api/v1/offers/compare/",
                body={"offerIds": ["{{offerId}}"]},
            ),
            request(name="Get offer", method="GET", path="/api/v1/offers/{{offerId}}/"),
            request(
                name="Update offer",
                method="PATCH",
                path="/api/v1/offers/{{offerId}}/",
                body={"status": "ACCEPTED", "notes": "Accepted verbally."},
            ),
            request(name="Delete offer", method="DELETE", path="/api/v1/offers/{{offerId}}/"),
            request(
                name="List offer components",
                method="GET",
                path="/api/v1/offers/{{offerId}}/components/",
            ),
            request(
                name="Create offer component",
                method="POST",
                path="/api/v1/offers/{{offerId}}/components/",
                save_id_to="componentId",
                body={
                    "type": "BONUS",
                    "amount": 20000,
                    "currency": "USD",
                    "period": "ANNUAL",
                    "notes": "Performance bonus target",
                },
            ),
            request(
                name="Update offer component",
                method="PATCH",
                path="/api/v1/offers/{{offerId}}/components/{{componentId}}/",
                body={"amount": 25000},
            ),
            request(
                name="Delete offer component",
                method="DELETE",
                path="/api/v1/offers/{{offerId}}/components/{{componentId}}/",
            ),
            request(
                name="Compensation benchmarks",
                method="GET",
                path="/api/v1/compensation/benchmarks/",
                query=[
                    ("role", "Backend Engineer"),
                    ("countryId", "{{countryId}}"),
                    ("level", "SENIOR"),
                ],
            ),
        ],
    )

    extension = folder(
        "Browser Extension",
        "User-scoped JWT clipping and profile sync. Phase 10.",
        [
            request(
                name="Register installation",
                method="POST",
                path="/api/v1/extension/register/",
                body={
                    "extensionVersion": "1.0.0",
                    "browser": "Chrome",
                    "os": "Windows",
                },
            ),
            request(
                name="Heartbeat",
                method="POST",
                path="/api/v1/extension/heartbeat/",
                body={"extensionVersion": "1.0.0"},
            ),
            request(name="Extension profile", method="GET", path="/api/v1/extension/profile/"),
            request(
                name="Check duplicate job",
                method="POST",
                path="/api/v1/extension/jobs/check-duplicate/",
                body={
                    "sourceCode": "linkedin",
                    "externalJobId": "123456789",
                    "sourceUrl": "https://www.linkedin.com/jobs/view/123456789",
                    "companyName": "Acme Inc",
                    "title": "Backend Engineer",
                    "location": "San Francisco, CA",
                },
            ),
            request(
                name="Clip job",
                method="POST",
                path="/api/v1/extension/jobs/clip/",
                idempotent=True,
                save_id_to="jobId",
                body={
                    "sourceCode": "linkedin",
                    "externalJobId": "123456789",
                    "sourceUrl": "https://www.linkedin.com/jobs/view/123456789",
                    "applicationUrl": "https://boards.greenhouse.io/acme/jobs/1",
                    "title": "Backend Engineer",
                    "companyName": "Acme Inc",
                    "location": "San Francisco, CA",
                    "description": "Build APIs in Python and Django.",
                    "workModel": "HYBRID",
                    "jobType": "FULL_TIME",
                    "h1bAvailable": True,
                },
            ),
            request(
                name="Bulk clip jobs",
                method="POST",
                path="/api/v1/extension/jobs/bulk-clip/",
                idempotent=True,
                body={
                    "jobs": [
                        {
                            "sourceCode": "indeed",
                            "externalJobId": "abc-1",
                            "sourceUrl": "https://www.indeed.com/viewjob?jk=abc1",
                            "title": "Platform Engineer",
                            "companyName": "Example Labs",
                            "location": "Remote, United States",
                        }
                    ]
                },
            ),
            request(
                name="Autofill event",
                method="POST",
                path="/api/v1/extension/autofill-events/",
                body={
                    "sourceCode": "greenhouse",
                    "sourceUrl": "https://boards.greenhouse.io/acme/jobs/1",
                    "fieldsFilled": ["name", "email", "phone", "resume"],
                },
            ),
        ],
    )

    dashboard = folder(
        "Dashboard & Feedback",
        "Aggregated dashboard metrics and product feedback. Phases 11 and 12.",
        [
            request(name="Dashboard summary", method="GET", path="/api/v1/dashboard/summary/"),
            request(
                name="Submit feedback",
                method="POST",
                path="/api/v1/feedback/",
                public=False,
                body={
                    "category": "BUG",
                    "message": "The Kanban column did not update after a status change.",
                    "pageUrl": "https://app.ezyjob.local/applications",
                    "page": "Job Application Tracker",
                    "type": "Bug Report",
                    "rating": 3,
                    "metadata": {"browser": "Chrome", "viewport": "1440x900"},
                },
            ),
        ],
    )

    employer = folder(
        "Employer",
        (
            "Employer portal APIs. Use an employer Bearer token "
            "(login with {{employerEmail}} / {{employerPassword}} or "
            "POST /api/v1/auth/register/employer/).\n\n"
            "Create job saves {{employerJobId}}. Publish submits the listing for "
            "admin approval (status=pending_approval)."
        ),
        [
            request(
                name="Register employer",
                method="POST",
                path="/api/v1/auth/register/employer/",
                public=True,
                description="Creates an employer account and returns JWT tokens.",
                body={
                    "email": "{{employerEmail}}",
                    "password": "{{employerPassword}}",
                    "firstName": "Morgan",
                    "lastName": "Recruiter",
                    "companyName": "Acme Hiring Co",
                    "website": "https://acme-hiring.example",
                    "companySize": "11-50",
                    "industry": "Software",
                    "headquarters": "San Francisco, CA",
                    "companyLinkedin": "https://linkedin.com/company/acme-hiring",
                    "roleTitle": "Head of Talent",
                    "phone": "+1 415 555 0100",
                    "workAuth": ["US Citizen", "H-1B Transfer"],
                    "jobTitle": "Senior Backend Engineer",
                    "jobType": "Full-Time",
                    "jobLocationType": "Remote",
                    "salaryRange": "$140,000 - $175,000",
                    "jobDescription": "Build and scale the hiring platform APIs.",
                    "acceptedTerms": True,
                },
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="Login as employer",
                method="POST",
                path="/api/v1/auth/login/",
                public=True,
                description="Authenticate as employer. Saves accessToken/refreshToken.",
                body={
                    "email": "{{employerEmail}}",
                    "password": "{{employerPassword}}",
                },
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="Get employer profile",
                method="GET",
                path="/api/v1/employers/profile/",
            ),
            request(
                name="Update employer profile",
                method="PATCH",
                path="/api/v1/employers/profile/",
                body={
                    "phone": "+1 415 555 0199",
                    "title": "VP Talent",
                    "firstName": "Morgan",
                    "lastName": "Recruiter",
                },
            ),
            request(
                name="Get company profile",
                method="GET",
                path="/api/v1/employers/company/",
            ),
            request(
                name="Update company profile",
                method="PATCH",
                path="/api/v1/employers/company/",
                body={
                    "name": "Acme Hiring Co",
                    "website": "https://acme-hiring.example",
                    "industry": "Software",
                    "companySize": "51-200",
                    "location": "San Francisco, CA",
                    "description": "We help teams hire faster.",
                    "contactEmail": "{{employerEmail}}",
                    "contactPhone": "+1 415 555 0199",
                    "linkedinUrl": "https://linkedin.com/company/acme-hiring",
                    "acceptedWorkAuthorizations": ["US Citizen", "H-1B Transfer"],
                    "acceptedTerms": True,
                },
            ),
            request(
                name="Upload company logo",
                method="POST",
                path="/api/v1/employers/company/logo/",
                description="multipart/form-data with file field.",
                formdata=[
                    {
                        "key": "file",
                        "type": "file",
                        "src": [],
                        "description": "Choose a PNG/JPG logo",
                    }
                ],
            ),
            request(
                name="Employer dashboard",
                method="GET",
                path="/api/v1/employers/dashboard/",
            ),
            request(
                name="List employer jobs",
                method="GET",
                path="/api/v1/employer/jobs/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="Create employer job (draft)",
                method="POST",
                path="/api/v1/employer/jobs/",
                description="Creates a draft job. Saves {{employerJobId}}.",
                body={
                    "title": "Staff Platform Engineer",
                    "description": "Own reliability and developer experience for hiring workflows.",
                    "location": "Remote / US",
                    "workMode": "remote",
                    "employmentType": "Full-Time",
                    "experienceLevel": "Senior",
                    "salaryMin": 160000,
                    "salaryMax": 210000,
                    "currency": "USD",
                    "h1bAvailable": True,
                    "eVerify": True,
                    "requiresClearance": False,
                    "department": "Engineering",
                    "skills": ["Python", "Django", "PostgreSQL", "AWS"],
                    "status": "draft",
                },
                save_id_to="employerJobId",
            ),
            request(
                name="Get employer job",
                method="GET",
                path="/api/v1/employer/jobs/{{employerJobId}}/",
            ),
            request(
                name="Update employer job",
                method="PATCH",
                path="/api/v1/employer/jobs/{{employerJobId}}/",
                body={
                    "title": "Staff Platform Engineer",
                    "description": "Updated description with stronger ownership language.",
                    "salaryMax": 220000,
                    "skills": ["Python", "Django", "PostgreSQL", "AWS", "Kubernetes"],
                },
            ),
            request(
                name="Publish employer job (submit for approval)",
                method="POST",
                path="/api/v1/employer/jobs/{{employerJobId}}/publish/",
                description="Sets status to pending_approval until an admin approves it.",
            ),
            request(
                name="Close employer job",
                method="POST",
                path="/api/v1/employer/jobs/{{employerJobId}}/close/",
            ),
            request(
                name="Reopen employer job",
                method="POST",
                path="/api/v1/employer/jobs/{{employerJobId}}/reopen/",
                description="Reopens and re-submits for admin approval.",
            ),
            request(
                name="Duplicate employer job",
                method="POST",
                path="/api/v1/employer/jobs/{{employerJobId}}/duplicate/",
                save_id_to="employerJobId",
            ),
            request(
                name="Job candidate matches",
                method="GET",
                path="/api/v1/employer/jobs/{{employerJobId}}/matches/",
            ),
            request(
                name="List applicants (all jobs)",
                method="GET",
                path="/api/v1/employer/applicants/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="List applicants for job",
                method="GET",
                path="/api/v1/employer/jobs/{{employerJobId}}/applicants/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="Get applicant",
                method="GET",
                path="/api/v1/employer/applicants/{{employerApplicantId}}/",
            ),
            request(
                name="Update applicant status",
                method="PATCH",
                path="/api/v1/employer/applicants/{{employerApplicantId}}/status/",
                body={"status": "screening"},
            ),
            request(
                name="Shortlist applicant",
                method="POST",
                path="/api/v1/employer/applicants/{{employerApplicantId}}/shortlist/",
                body={"shortlisted": True},
            ),
            request(
                name="Get applicant resume",
                method="GET",
                path="/api/v1/employer/applicants/{{employerApplicantId}}/resume/",
            ),
            request(
                name="Talent search",
                method="GET",
                path="/api/v1/employer/talent/",
                query=[
                    ("q", "python"),
                    ("workAuth", "H-1B"),
                    ("experience", "3"),
                    ("workMode", "remote"),
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
            ),
        ],
    )

    admin = folder(
        "Admin Console",
        (
            "Platform admin APIs. Requires is_staff or role=ADMIN Bearer token.\n"
            "Login with {{adminEmail}} / {{adminPassword}} first.\n\n"
            "Create/list actions save useful ids into environment variables "
            "(candidateId, employerCompanyId, employerJobId, promoCode, feedbackId, sourceId)."
        ),
        [
            request(
                name="Login as admin",
                method="POST",
                path="/api/v1/auth/login/",
                public=True,
                description="Authenticate as platform admin. Saves accessToken/refreshToken.",
                body={"email": "{{adminEmail}}", "password": "{{adminPassword}}"},
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="Admin dashboard",
                method="GET",
                path="/api/v1/admin/dashboard/",
            ),
            request(
                name="List candidates",
                method="GET",
                path="/api/v1/admin/candidates/",
                query=[
                    ("status", "all"),
                    ("plan", "all"),
                    ("q", ""),
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
            ),
            request(
                name="Get candidate",
                method="GET",
                path="/api/v1/admin/candidates/{{candidateId}}/",
            ),
            request(
                name="Suspend candidate",
                method="POST",
                path="/api/v1/admin/candidates/{{candidateId}}/suspend/",
            ),
            request(
                name="Reactivate candidate",
                method="POST",
                path="/api/v1/admin/candidates/{{candidateId}}/reactivate/",
            ),
            request(
                name="Clear candidate flag",
                method="POST",
                path="/api/v1/admin/candidates/{{candidateId}}/clear-flag/",
            ),
            request(
                name="Save candidate notes",
                method="PUT",
                path="/api/v1/admin/candidates/{{candidateId}}/notes/",
                body={"text": "Reviewed profile. Follow up after resume update."},
            ),
            request(
                name="Grant PRO subscription",
                method="POST",
                path="/api/v1/admin/candidates/{{candidateId}}/subscription/",
                body={"plan": "pro"},
            ),
            request(
                name="Revoke PRO subscription",
                method="POST",
                path="/api/v1/admin/candidates/{{candidateId}}/subscription/",
                body={"plan": "free"},
            ),
            request(
                name="List employers",
                method="GET",
                path="/api/v1/admin/employers/",
                query=[
                    ("verification", "all"),
                    ("status", "all"),
                    ("q", ""),
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
            ),
            request(
                name="Create employer",
                method="POST",
                path="/api/v1/admin/employers/",
                body={
                    "name": "Nexus Quantum AI",
                    "domain": "nexusquantum.example",
                    "industry": "Quantum Computing",
                    "contactName": "Tariq Al-Mansoor",
                    "contactEmail": "tariq@nexusquantum.example",
                },
                save_id_to="employerCompanyId",
                save_id_field="id",
            ),
            request(
                name="Get employer",
                method="GET",
                path="/api/v1/admin/employers/{{employerCompanyId}}/",
            ),
            request(
                name="Verify employer",
                method="POST",
                path="/api/v1/admin/employers/{{employerCompanyId}}/verify/",
            ),
            request(
                name="Suspend employer",
                method="POST",
                path="/api/v1/admin/employers/{{employerCompanyId}}/suspend/",
            ),
            request(
                name="Reactivate employer",
                method="POST",
                path="/api/v1/admin/employers/{{employerCompanyId}}/reactivate/",
            ),
            request(
                name="List employer jobs (approvals)",
                method="GET",
                path="/api/v1/admin/jobs/",
                query=[
                    ("status", "pending_approval"),
                    ("dept", "all"),
                    ("q", ""),
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
            ),
            request(
                name="Approve employer job",
                method="POST",
                path="/api/v1/admin/jobs/{{employerJobId}}/approve/",
            ),
            request(
                name="Reject employer job",
                method="POST",
                path="/api/v1/admin/jobs/{{employerJobId}}/reject/",
                body={
                    "reason": "Missing verifiable company address and compensation disclosure."
                },
            ),
            request(
                name="List promo codes",
                method="GET",
                path="/api/v1/admin/promotions/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="Create promo code",
                method="POST",
                path="/api/v1/admin/promotions/",
                body={
                    "code": "EZYJOB20",
                    "label": "20% OFF Special Launch Discount",
                    "type": "percent",
                    "val": 20,
                    "plan": "all",
                    "limit": 1500,
                    "expiry": "2026-12-31",
                },
                save_id_to="promoCode",
                save_id_field="code",
            ),
            request(
                name="Pause promo code",
                method="PATCH",
                path="/api/v1/admin/promotions/{{promoCode}}/",
                body={"active": False},
            ),
            request(
                name="Activate promo code",
                method="PATCH",
                path="/api/v1/admin/promotions/{{promoCode}}/",
                body={"active": True},
            ),
            request(
                name="List admin team",
                method="GET",
                path="/api/v1/admin/users/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="Invite admin",
                method="POST",
                path="/api/v1/admin/users/",
                body={
                    "name": "Ayesha Rahman",
                    "email": "ayesha.r@ezyjob.example",
                    "roleLabel": "Job Approval Manager",
                },
            ),
            request(
                name="List feedback",
                method="GET",
                path="/api/v1/admin/feedback/",
                query=[("status", "all"), ("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="Advance feedback status",
                method="PATCH",
                path="/api/v1/admin/feedback/{{feedbackId}}/",
                body={"status": "In Review"},
            ),
            request(
                name="List job sources",
                method="GET",
                path="/api/v1/admin/sources/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
            request(
                name="Create job source",
                method="POST",
                path="/api/v1/admin/sources/",
                body={
                    "name": "Greenhouse ATS API",
                    "code": "greenhouse",
                    "hostLabel": "greenhouse.io API v2",
                    "integrationType": "native_api",
                    "status": "active",
                    "healthStatus": "healthy",
                    "endpointUrl": "https://harvest.greenhouse.io",
                    "notes": "Native Greenhouse Harvest API.",
                },
                save_id_to="sourceId",
            ),
            request(
                name="Force sync job source",
                method="POST",
                path="/api/v1/admin/sources/{{sourceId}}/sync/",
            ),
            request(
                name="Refresh all active sources",
                method="POST",
                path="/api/v1/admin/sources/refresh/",
            ),
            request(
                name="Toggle job source status",
                method="POST",
                path="/api/v1/admin/sources/{{sourceId}}/status/",
                body={"status": "inactive"},
            ),
            request(
                name="List audit logs",
                method="GET",
                path="/api/v1/admin/audit-logs/",
                query=[("page", "1"), ("pageSize", "20")],
            ),
        ],
    )

    ezyai = folder(
        "EzyAI",
        (
            "Authenticated candidate APIs for EzyAI interview sessions.\n\n"
            "Import this file and `EzyJob.postman_environment.json`.\n"
            "Run Login as candidate first so `{{accessToken}}` is saved.\n"
            "All routes require a candidate Bearer token. Login sessions stay on "
            "`/api/v1/auth/sessions/` and are unrelated.\n\n"
            "Create session saves `data.id` into `{{ezyaiSessionId}}`.\n"
            "Session `createdAt` / `updatedAt` are milliseconds since the Unix epoch.\n"
            "`{id}` accepts the server UUID or the original local `clientId`.\n\n"
            "Optional list filters: category=interview|regular|mock, status=active|past, q, page, pageSize.\n"
            "Resume uploads use multipart field `resumeFile` (.pdf, .doc, .docx, .txt, max 10 MB)."
        ),
        [
            request(
                name="Login as candidate",
                method="POST",
                path="/api/v1/auth/login/",
                public=True,
                description="Authenticate as a candidate. Saves accessToken and refreshToken.",
                body={"email": "{{email}}", "password": "{{password}}"},
                tests=TOKEN_CAPTURE_SCRIPT,
            ),
            request(
                name="List EzyAI sessions",
                method="GET",
                path="/api/v1/ezyai/sessions/",
                query=[
                    ("page", "1"),
                    ("pageSize", "20"),
                ],
                description=(
                    "Returns the current user's sessions newest first, plus "
                    "`activeSessionId` and category counts.\n\n"
                    "Example response data:\n"
                    "```\n"
                    "{\n"
                    '  "sessions": [{"id": "...", "company": "Acme", "createdAt": 1734770000000}],\n'
                    '  "activeSessionId": "...",\n'
                    '  "counts": {"all": 1, "interview": 1, "regular": 0, "mock": 0}\n'
                    "}\n"
                    "```"
                ),
            ),
            request(
                name="Create EzyAI session",
                method="POST",
                path="/api/v1/ezyai/sessions/",
                description=(
                    "Creates a session, makes it active, and copies model/autoAnswer/"
                    "guidance/style/tone/length into default preferences. "
                    "Company is required unless jobLink is provided. "
                    "Optional `clientId` preserves a browser-generated id."
                ),
                body={
                    "clientId": "sess_1734770000000",
                    "category": "interview",
                    "jobLink": "https://job-boards.greenhouse.io/acme/jobs/staff-engineer",
                    "company": "Acme",
                    "role": "Staff Engineer",
                    "jobDesc": "Build interview tooling.",
                    "resumeName": "No resume attached",
                    "resumeSummary": "",
                    "model": "gpt-4o",
                    "autoAnswer": True,
                    "guidance": "",
                    "style": "bullets",
                    "tone": "confident",
                    "length": "medium",
                },
                save_id_to="ezyaiSessionId",
                save_id_field="id",
            ),
            request(
                name="Create EzyAI session with resume",
                method="POST",
                path="/api/v1/ezyai/sessions/",
                description=(
                    "Creates a session with an uploaded resume. Attach a .pdf, .doc, "
                    ".docx, or .txt file to `resumeFile` before sending. Max 10 MB."
                ),
                formdata=[
                    {"key": "category", "type": "text", "value": "interview"},
                    {"key": "company", "type": "text", "value": "Acme"},
                    {"key": "role", "type": "text", "value": "Staff Engineer"},
                    {
                        "key": "jobLink",
                        "type": "text",
                        "value": "https://job-boards.greenhouse.io/acme/jobs/staff-engineer",
                    },
                    {"key": "jobDesc", "type": "text", "value": "Build interview tooling."},
                    {"key": "model", "type": "text", "value": "gpt-4o"},
                    {"key": "autoAnswer", "type": "text", "value": "true"},
                    {"key": "style", "type": "text", "value": "bullets"},
                    {"key": "tone", "type": "text", "value": "confident"},
                    {"key": "length", "type": "text", "value": "medium"},
                    {"key": "resumeFile", "type": "file", "src": ""},
                ],
                save_id_to="ezyaiSessionId",
                save_id_field="id",
            ),
            request(
                name="Get EzyAI session",
                method="GET",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/",
                description="Returns one owned session, including transcript, lastQuestion, and lastAnswer.",
            ),
            request(
                name="Update EzyAI session",
                method="PATCH",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/",
                description=(
                    "Updates editable fields. Transcript, lastQuestion, and lastAnswer "
                    "are preserved unless the request explicitly changes them. "
                    "Preference fields also update default preferences."
                ),
                body={"role": "Principal Engineer", "guidance": "Use STAR examples."},
            ),
            request(
                name="Replace EzyAI session resume",
                method="PATCH",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/",
                description="Replaces the uploaded resume. Attach a file to `resumeFile` before sending.",
                formdata=[
                    {"key": "resumeFile", "type": "file", "src": ""},
                ],
            ),
            request(
                name="Activate EzyAI session",
                method="POST",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/activate/",
                description="Sets this session as the current user's active session.",
            ),
            request(
                name="Get EzyAI sync state",
                method="GET",
                path="/api/v1/ezyai/sessions/state/",
                description=(
                    "Combined state for website and desktop sync. Includes each "
                    "session transcript, lastQuestion, lastAnswer, activeSessionId, and prefs."
                ),
            ),
            request(
                name="Get EzyAI preferences",
                method="GET",
                path="/api/v1/ezyai/preferences/",
            ),
            request(
                name="Replace EzyAI preferences",
                method="PUT",
                path="/api/v1/ezyai/preferences/",
                body={
                    "model": "gpt-4o",
                    "autoAnswer": True,
                    "guidance": "",
                    "style": "bullets",
                    "tone": "confident",
                    "length": "medium",
                },
            ),
            request(
                name="Append EzyAI transcript",
                method="POST",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/transcript/",
                body={
                    "lines": [
                        {
                            "t": 1734770000000,
                            "text": "Tell me about yourself",
                            "source": "mic",
                        }
                    ]
                },
                description="Appends transcript lines and keeps only the latest 500.",
            ),
            request(
                name="Clear EzyAI transcript",
                method="DELETE",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/transcript/",
            ),
            request(
                name="Update EzyAI live session",
                method="PATCH",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/live/",
                body={
                    "lastQuestion": "Tell me about yourself",
                    "lastAnswer": "I build reliable systems.",
                    "model": "gpt-4o",
                    "autoAnswer": True,
                },
                description="Desktop live-session update. Does not overwrite other session details.",
            ),
            request(
                name="Import local EzyAI sessions",
                method="POST",
                path="/api/v1/ezyai/sessions/import/",
                description=(
                    "Idempotent import of the browser localStorage shape. "
                    "The original local `id` is stored as `clientId`. "
                    "Returns combined state plus `idMap` from clientId to server id."
                ),
                body={
                    "sessions": [
                        {
                            "id": "sess_1734770000000",
                            "createdAt": 1734770000000,
                            "category": "interview",
                            "jobLink": "",
                            "company": "Job-boards",
                            "role": "5072375101",
                            "jobDesc": "",
                            "resumeName": "No resume attached",
                            "resumeSummary": "",
                            "model": "gpt-4o",
                            "autoAnswer": True,
                            "guidance": "",
                            "style": "bullets",
                            "tone": "confident",
                            "length": "medium",
                            "lastQuestion": "",
                            "lastAnswer": "",
                            "transcript": [],
                        }
                    ],
                    "activeSessionId": "sess_1734770000000",
                    "prefs": {},
                },
            ),
            request(
                name="Parse EzyAI job link",
                method="POST",
                path="/api/v1/ezyai/job-link/",
                body={
                    "url": "https://www.job-boards.greenhouse.io/acme/jobs/staff-engineer"
                },
                description=(
                    "Derives company, role, and description from an http(s) URL "
                    "using the same rules as the website Fetch button."
                ),
            ),
            request(
                name="Download EzyAI resume",
                method="GET",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/resume/",
                description="Downloads the uploaded resume file for an owned session.",
            ),
            request(
                name="Delete EzyAI session",
                method="DELETE",
                path="/api/v1/ezyai/sessions/{{ezyaiSessionId}}/",
                description=(
                    "Deletes the session, transcript, and uploaded resume. "
                    "If it was active, the most recently created remaining session becomes active."
                ),
            ),
        ],
    )

    return {
        "00-Health-and-Meta": health,
        "01-Authentication": auth,
        "02-Profile": profile,
        "03-Onboarding": onboarding,
        "04-Lookups": lookups,
        "05-Jobs": jobs,
        "06-Saved-Searches": saved_searches,
        "07-Recommendations": recommendations,
        "08-Applications": applications,
        "09-Documents": documents,
        "10-Cover-Letter-Templates": templates,
        "11-Tools": tools,
        "12-Notifications": notifications,
        "13-Reminders": reminders,
        "14-Calendar": calendar,
        "15-Offers-and-Compensation": compensation,
        "16-Browser-Extension": extension,
        "17-Dashboard-and-Feedback": dashboard,
        "19-Employer": employer,
        "20-Admin-Console": admin,
        "21-EzyAI": ezyai,
    }


def environment() -> dict:
    values = [
        env_value("baseUrl", "http://127.0.0.1:8000", "Django runserver origin, no trailing slash"),
        env_value("email", "candidate@example.com"),
        env_value("password", "StrongPass123!"),
        env_value("accessToken", "", "Set automatically by Login / Register / Refresh"),
        env_value("refreshToken", "", "Set automatically by Login / Register / Refresh"),
        env_value("userId", ""),
        env_value("googleIdToken", ""),
        env_value("emailVerificationToken", ""),
        env_value("passwordResetToken", ""),
        env_value("sessionId", ""),
        env_value("countryId", ""),
        env_value("regionId", ""),
        env_value("workModelId", ""),
        env_value("jobTypeId", ""),
        env_value("experienceLevelId", ""),
        env_value("workAuthorizationId", ""),
        env_value("skillId", ""),
        env_value("targetRoleId", ""),
        env_value("experienceId", ""),
        env_value("educationId", ""),
        env_value("jobId", ""),
        env_value("companyId", ""),
        env_value("savedSearchId", ""),
        env_value("applicationId", ""),
        env_value("noteId", ""),
        env_value("contactId", ""),
        env_value("interviewId", ""),
        env_value("documentId", ""),
        env_value("applicationDocumentId", ""),
        env_value("templateId", ""),
        env_value("atsAnalysisId", ""),
        env_value("conversionId", ""),
        env_value("notificationId", ""),
        env_value("reminderId", ""),
        env_value("calendarConnectionId", ""),
        env_value("calendarRedirectUri", "http://127.0.0.1:8000/api/v1/calendar/google/callback/"),
        env_value("oauthCode", ""),
        env_value("oauthState", ""),
        env_value("offerId", ""),
        env_value("componentId", ""),
        env_value("sourceId", "", "Job source public id. Set by Create job source."),
        env_value("employerEmail", "employer@example.com", "Employer login email"),
        env_value("employerPassword", "StrongPass123!", "Employer login password"),
        env_value("adminEmail", "admin@example.com", "Admin login email (staff/role=ADMIN)"),
        env_value("adminPassword", "StrongPass123!", "Admin login password"),
        env_value("employerJobId", "", "Set by Create employer job / Duplicate"),
        env_value("employerApplicantId", "", "Set manually from List applicants"),
        env_value("employerCompanyId", "", "Set by Admin Create employer"),
        env_value("candidateId", "", "Candidate public id for admin actions"),
        env_value("promoCode", "", "Set by Admin Create promo code"),
        env_value("feedbackId", "", "Feedback public id for admin triage"),
        env_value("ezyaiSessionId", "", "EzyAI session public id. Set by Create EzyAI session."),
    ]
    return {
        "id": uid(),
        "name": "EzyJob Local",
        "values": values,
        "_postman_variable_scope": "environment",
    }


def count_requests(items: list[dict]) -> int:
    total = 0
    for item in items:
        if "item" in item:
            total += count_requests(item["item"])
        else:
            total += 1
    return total


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    modules = build_modules()
    env = environment()
    write_json(OUT_DIR / "EzyJob.postman_environment.json", env)

    all_folders = list(modules.values())
    master = collection(
        "EzyJob API",
        (
            "Complete EzyJob backend API collection.\n\n"
            "Import this file and `EzyJob.postman_environment.json`.\n"
            "Select the EzyJob Local environment.\n"
            "Run Authentication → Register or Login first so `accessToken` is saved.\n\n"
            "JSON bodies use camelCase. Protected routes send Bearer {{accessToken}}.\n"
            "JSON bodies use camelCase. Protected routes send Bearer {{accessToken}}.\n"
            "Employer folder needs an employer token; Admin Console needs staff/ADMIN.\n"
            "Also see standalone `18-Job-Sources.postman_collection.json` for source CRUD detail."
        ),
        all_folders,
    )
    write_json(OUT_DIR / "EzyJob.postman_collection.json", master)

    for filename, folder_item in modules.items():
        module_collection = collection(
            f"EzyJob - {folder_item['name']}",
            folder_item.get("description", ""),
            folder_item["item"],
        )
        write_json(OUT_DIR / f"{filename}.postman_collection.json", module_collection)

    print(f"Wrote environment + master + {len(modules)} module collections")
    print(f"Total requests: {count_requests(all_folders)}")


if __name__ == "__main__":
    main()
