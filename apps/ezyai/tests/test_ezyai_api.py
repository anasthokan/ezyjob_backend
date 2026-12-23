import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import UserRole
from apps.ezyai.models import EzyAISession

User = get_user_model()

SESSION_PAYLOAD = {
    "category": "interview",
    "jobLink": "https://job-boards.greenhouse.io/acme/jobs/staff-engineer",
    "company": "Acme",
    "role": "Staff Engineer",
    "jobDesc": "Build interview tooling.",
    "resumeName": "No resume attached",
    "resumeSummary": "",
    "model": "gpt-4o",
    "autoAnswer": True,
    "guidance": "Be concise.",
    "style": "bullets",
    "tone": "confident",
    "length": "medium",
}


def _auth_client(email: str, role: str = UserRole.CANDIDATE) -> APIClient:
    client = APIClient()
    user = User.objects.create_user(
        email=email, password="StrongPass123!", role=role
    )
    login = client.post(
        "/api/v1/auth/login/",
        {"email": email, "password": "StrongPass123!"},
        format="json",
    )
    token = login.json()["data"]["accessToken"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    client.user = user
    return client


@pytest.fixture
def candidate(db):
    return _auth_client("ezyai-candidate@example.com")


@pytest.fixture
def other_candidate(db):
    return _auth_client("ezyai-other@example.com")


def _create_session(client, **overrides):
    payload = {**SESSION_PAYLOAD, **overrides}
    response = client.post("/api/v1/ezyai/sessions/", payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED, response.json()
    return response.json()["data"]


@pytest.mark.django_db
def test_unauthenticated_requests_are_rejected(api_client):
    endpoints = [
        ("get", "/api/v1/ezyai/sessions/"),
        ("post", "/api/v1/ezyai/sessions/"),
        ("get", "/api/v1/ezyai/sessions/state/"),
        ("get", "/api/v1/ezyai/preferences/"),
        ("put", "/api/v1/ezyai/preferences/"),
        ("post", "/api/v1/ezyai/sessions/import/"),
        ("post", "/api/v1/ezyai/job-link/"),
    ]
    for method, path in endpoints:
        response = getattr(api_client, method)(path, {}, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.json()["success"] is False


@pytest.mark.django_db
def test_employer_cannot_access_ezyai_sessions():
    client = _auth_client("ezyai-employer@example.com", role=UserRole.EMPLOYER)
    response = client.get("/api/v1/ezyai/sessions/")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_create_list_retrieve_update_and_delete(candidate):
    created = _create_session(candidate)
    session_id = created["id"]
    assert created["company"] == "Acme"
    assert created["role"] == "Staff Engineer"
    assert created["category"] == "interview"
    assert created["autoAnswer"] is True
    assert isinstance(created["createdAt"], int)
    assert created["transcript"] == []
    assert created["resumeUrl"] is None

    listed = candidate.get("/api/v1/ezyai/sessions/")
    assert listed.status_code == status.HTTP_200_OK
    body = listed.json()["data"]
    assert body["activeSessionId"] == session_id
    assert body["counts"]["all"] == 1
    assert body["counts"]["interview"] == 1
    assert body["sessions"][0]["id"] == session_id
    assert "transcript" not in body["sessions"][0]
    assert listed.json()["meta"]["pagination"]["totalRecords"] == 1

    retrieved = candidate.get(f"/api/v1/ezyai/sessions/{session_id}/")
    assert retrieved.status_code == status.HTTP_200_OK
    assert retrieved.json()["data"]["jobDesc"] == "Build interview tooling."
    assert retrieved.json()["data"]["transcript"] == []

    patched = candidate.patch(
        f"/api/v1/ezyai/sessions/{session_id}/",
        {"role": "Principal Engineer", "company": "Acme Corp"},
        format="json",
    )
    assert patched.status_code == status.HTTP_200_OK
    assert patched.json()["data"]["role"] == "Principal Engineer"
    assert patched.json()["data"]["lastQuestion"] == ""
    assert patched.json()["data"]["transcript"] == []

    deleted = candidate.delete(f"/api/v1/ezyai/sessions/{session_id}/")
    assert deleted.status_code == status.HTTP_200_OK
    assert deleted.json()["data"]["activeSessionId"] is None
    missing = candidate.get(f"/api/v1/ezyai/sessions/{session_id}/")
    assert missing.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_create_requires_company_or_job_link(candidate):
    response = candidate.post(
        "/api/v1/ezyai/sessions/",
        {"role": "Engineer"},
        format="json",
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST

    created = candidate.post(
        "/api/v1/ezyai/sessions/",
        {"jobLink": "https://www.example.com/jobs/backend-engineer"},
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED
    assert created.json()["data"]["company"] == "Target Company"


@pytest.mark.django_db
def test_rejects_unknown_choice_values(candidate):
    response = candidate.post(
        "/api/v1/ezyai/sessions/",
        {**SESSION_PAYLOAD, "model": "unknown-model"},
        format="json",
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_filter_by_category_status_and_search(candidate):
    interview = _create_session(candidate, company="Globex", role="Designer")
    regular = _create_session(
        candidate, category="regular", company="Initech", role="Analyst"
    )
    mock = _create_session(candidate, category="mock", company="Umbrella", role="Nurse")

    by_category = candidate.get("/api/v1/ezyai/sessions/?category=regular")
    ids = [item["id"] for item in by_category.json()["data"]["sessions"]]
    assert ids == [regular["id"]]
    assert by_category.json()["data"]["counts"]["all"] == 3
    assert by_category.json()["data"]["counts"]["mock"] == 1

    active = candidate.get("/api/v1/ezyai/sessions/?status=active")
    assert [item["id"] for item in active.json()["data"]["sessions"]] == [mock["id"]]

    past = candidate.get("/api/v1/ezyai/sessions/?status=past")
    past_ids = {item["id"] for item in past.json()["data"]["sessions"]}
    assert past_ids == {interview["id"], regular["id"]}

    search = candidate.get("/api/v1/ezyai/sessions/?q=inite")
    assert [item["id"] for item in search.json()["data"]["sessions"]] == [regular["id"]]

    role_search = candidate.get("/api/v1/ezyai/sessions/?q=NUR")
    assert [item["id"] for item in role_search.json()["data"]["sessions"]] == [mock["id"]]


@pytest.mark.django_db
def test_activate_session_and_delete_active_session(candidate):
    first = _create_session(candidate, company="First Co")
    second = _create_session(candidate, company="Second Co")
    assert (
        candidate.get("/api/v1/ezyai/sessions/state/").json()["data"]["activeSessionId"]
        == second["id"]
    )

    activated = candidate.post(f"/api/v1/ezyai/sessions/{first['id']}/activate/")
    assert activated.status_code == status.HTTP_200_OK
    assert activated.json()["data"]["activeSessionId"] == first["id"]

    deleted = candidate.delete(f"/api/v1/ezyai/sessions/{first['id']}/")
    assert deleted.status_code == status.HTTP_200_OK
    assert deleted.json()["data"]["activeSessionId"] == second["id"]

    candidate.delete(f"/api/v1/ezyai/sessions/{second['id']}/")
    state = candidate.get("/api/v1/ezyai/sessions/state/")
    assert state.json()["data"]["activeSessionId"] is None
    assert state.json()["data"]["sessions"] == []


@pytest.mark.django_db
def test_preferences_read_and_replace(candidate):
    initial = candidate.get("/api/v1/ezyai/preferences/")
    assert initial.status_code == status.HTTP_200_OK
    assert initial.json()["data"] == {
        "model": "gpt-4o",
        "autoAnswer": True,
        "guidance": "",
        "style": "bullets",
        "tone": "confident",
        "length": "medium",
    }

    updated = candidate.put(
        "/api/v1/ezyai/preferences/",
        {
            "model": "gpt-4o-mini",
            "autoAnswer": False,
            "guidance": "Use STAR.",
            "style": "star",
            "tone": "formal",
            "length": "detailed",
        },
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    assert updated.json()["data"]["model"] == "gpt-4o-mini"
    assert updated.json()["data"]["autoAnswer"] is False
    assert updated.json()["data"]["style"] == "star"

    created = _create_session(candidate, model="claude-3-5-sonnet", style="technical")
    prefs = candidate.get("/api/v1/ezyai/preferences/")
    assert prefs.json()["data"]["model"] == "claude-3-5-sonnet"
    assert prefs.json()["data"]["style"] == "technical"
    assert created["model"] == "claude-3-5-sonnet"


@pytest.mark.django_db
def test_transcript_append_limit_and_clear(candidate):
    session = _create_session(candidate)
    session_id = session["id"]
    lines = [
        {"t": 1734770000000 + index, "text": f"Line {index}", "source": "mic"}
        for index in range(490)
    ]
    appended = candidate.post(
        f"/api/v1/ezyai/sessions/{session_id}/transcript/",
        {"lines": lines},
        format="json",
    )
    assert appended.status_code == status.HTTP_200_OK
    assert len(appended.json()["data"]["transcript"]) == 490

    extra = [
        {"t": 1734770001000 + index, "text": f"Later {index}", "source": "typed"}
        for index in range(20)
    ]
    capped = candidate.post(
        f"/api/v1/ezyai/sessions/{session_id}/transcript/",
        {"lines": extra},
        format="json",
    )
    transcript = capped.json()["data"]["transcript"]
    assert len(transcript) == 500
    assert transcript[0]["text"] == "Line 10"
    assert transcript[-1]["text"] == "Later 19"

    invalid = candidate.post(
        f"/api/v1/ezyai/sessions/{session_id}/transcript/",
        {"lines": [{"t": 1, "text": "Nope", "source": "speaker"}]},
        format="json",
    )
    assert invalid.status_code == status.HTTP_400_BAD_REQUEST

    cleared = candidate.delete(f"/api/v1/ezyai/sessions/{session_id}/transcript/")
    assert cleared.status_code == status.HTTP_200_OK
    assert cleared.json()["data"]["transcript"] == []


@pytest.mark.django_db
def test_live_update_does_not_overwrite_session_details(candidate):
    session = _create_session(candidate, lastQuestion="", lastAnswer="")
    session_id = session["id"]
    candidate.patch(
        f"/api/v1/ezyai/sessions/{session_id}/",
        {"lastQuestion": "Old question", "lastAnswer": "Old answer"},
        format="json",
    )
    live = candidate.patch(
        f"/api/v1/ezyai/sessions/{session_id}/live/",
        {
            "lastQuestion": "Tell me about yourself",
            "lastAnswer": "I build reliable systems.",
            "model": "gemini-2.5-flash",
            "autoAnswer": False,
        },
        format="json",
    )
    assert live.status_code == status.HTTP_200_OK
    data = live.json()["data"]
    assert data["lastQuestion"] == "Tell me about yourself"
    assert data["lastAnswer"] == "I build reliable systems."
    assert data["model"] == "gemini-2.5-flash"
    assert data["autoAnswer"] is False
    assert data["company"] == "Acme"
    assert data["role"] == "Staff Engineer"
    assert data["guidance"] == "Be concise."


@pytest.mark.django_db
def test_resume_upload_and_download(candidate):
    upload = SimpleUploadedFile(
        "resume.pdf", b"%PDF-1.4 ezyai resume", content_type="application/pdf"
    )
    created = candidate.post(
        "/api/v1/ezyai/sessions/",
        {**SESSION_PAYLOAD, "resumeFile": upload},
        format="multipart",
    )
    assert created.status_code == status.HTTP_201_CREATED, created.json()
    data = created.json()["data"]
    assert data["resumeName"] == "resume.pdf"
    assert data["resumeUrl"] == f"/api/v1/ezyai/sessions/{data['id']}/resume/"

    download = candidate.get(data["resumeUrl"])
    assert download.status_code == status.HTTP_200_OK
    assert b"%PDF-1.4 ezyai resume" in b"".join(download.streaming_content)

    rejected = candidate.post(
        "/api/v1/ezyai/sessions/",
        {
            **SESSION_PAYLOAD,
            "resumeFile": SimpleUploadedFile(
                "notes.exe", b"not a resume", content_type="application/octet-stream"
            ),
        },
        format="multipart",
    )
    assert rejected.status_code == status.HTTP_400_BAD_REQUEST

    replacement = SimpleUploadedFile(
        "updated.txt", b"plain resume", content_type="text/plain"
    )
    patched = candidate.patch(
        f"/api/v1/ezyai/sessions/{data['id']}/",
        {"resumeFile": replacement},
        format="multipart",
    )
    assert patched.status_code == status.HTTP_200_OK
    assert patched.json()["data"]["resumeName"] == "updated.txt"


@pytest.mark.django_db
def test_import_is_idempotent_and_maps_ids(candidate):
    payload = {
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
                "lastQuestion": "Why this role?",
                "lastAnswer": "Because of the mission.",
                "transcript": [
                    {"t": 1734770000000, "text": "Why this role?", "source": "mic"}
                ],
            }
        ],
        "activeSessionId": "sess_1734770000000",
        "prefs": {"model": "gpt-4o-mini", "style": "star"},
    }
    first = candidate.post("/api/v1/ezyai/sessions/import/", payload, format="json")
    assert first.status_code == status.HTTP_200_OK, first.json()
    state = first.json()["data"]
    id_map = {item["clientId"]: item["id"] for item in state["idMap"]}
    server_id = id_map["sess_1734770000000"]
    assert state["activeSessionId"] == server_id
    assert state["prefs"]["model"] == "gpt-4o-mini"
    assert state["sessions"][0]["clientId"] == "sess_1734770000000"
    assert state["sessions"][0]["createdAt"] == 1734770000000
    assert state["sessions"][0]["lastQuestion"] == "Why this role?"
    assert len(state["sessions"][0]["transcript"]) == 1

    payload["sessions"][0]["company"] = "Job-boards Updated"
    second = candidate.post("/api/v1/ezyai/sessions/import/", payload, format="json")
    assert second.status_code == status.HTTP_200_OK
    assert EzyAISession.objects.filter(client_id="sess_1734770000000").count() == 1
    second_map = {
        item["clientId"]: item["id"] for item in second.json()["data"]["idMap"]
    }
    assert second_map["sess_1734770000000"] == server_id
    assert second.json()["data"]["sessions"][0]["company"] == "Job-boards Updated"


@pytest.mark.django_db
def test_user_cannot_access_another_users_session(candidate, other_candidate):
    session = _create_session(candidate)
    session_id = session["id"]
    paths = [
        ("get", f"/api/v1/ezyai/sessions/{session_id}/"),
        ("patch", f"/api/v1/ezyai/sessions/{session_id}/"),
        ("delete", f"/api/v1/ezyai/sessions/{session_id}/"),
        ("post", f"/api/v1/ezyai/sessions/{session_id}/activate/"),
        ("post", f"/api/v1/ezyai/sessions/{session_id}/transcript/"),
        ("delete", f"/api/v1/ezyai/sessions/{session_id}/transcript/"),
        ("patch", f"/api/v1/ezyai/sessions/{session_id}/live/"),
    ]
    for method, path in paths:
        kwargs = {"format": "json"}
        if method in {"patch", "post"}:
            kwargs["data"] = {"company": "Hacker"} if method == "patch" else {}
            if path.endswith("/transcript/"):
                kwargs["data"] = {
                    "lines": [{"t": 1, "text": "stolen", "source": "typed"}]
                }
            if path.endswith("/live/"):
                kwargs["data"] = {"lastQuestion": "stolen"}
        response = getattr(other_candidate, method)(path, **kwargs)
        assert response.status_code == status.HTTP_404_NOT_FOUND, (method, path, response.json())

    listed = other_candidate.get("/api/v1/ezyai/sessions/")
    assert listed.json()["data"]["sessions"] == []
    owner = candidate.get(f"/api/v1/ezyai/sessions/{session_id}/")
    assert owner.status_code == status.HTTP_200_OK
    assert owner.json()["data"]["company"] == "Acme"


@pytest.mark.django_db
def test_job_link_helper_and_invalid_url(candidate):
    parsed = candidate.post(
        "/api/v1/ezyai/job-link/",
        {"url": "https://www.job-boards.greenhouse.io/acme/jobs/staff-engineer"},
        format="json",
    )
    assert parsed.status_code == status.HTTP_200_OK
    data = parsed.json()["data"]
    assert data["company"] == "Job-boards"
    assert data["role"] == "Staff Engineer"
    assert data["description"].startswith("Imported from job-boards.greenhouse.io:")

    empty_path = candidate.post(
        "/api/v1/ezyai/job-link/",
        {"url": "https://example.com"},
        format="json",
    )
    assert empty_path.json()["data"]["role"] == "Target Role"
    assert empty_path.json()["data"]["company"] == "Example"

    invalid = candidate.post(
        "/api/v1/ezyai/job-link/",
        {"url": "ftp://example.com/role"},
        format="json",
    )
    assert invalid.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_sync_state_includes_transcript_and_live_fields(candidate):
    session = _create_session(candidate)
    candidate.post(
        f"/api/v1/ezyai/sessions/{session['id']}/transcript/",
        {"lines": [{"t": 1734770000000, "text": "Hello", "source": "typed"}]},
        format="json",
    )
    candidate.patch(
        f"/api/v1/ezyai/sessions/{session['id']}/live/",
        {"lastQuestion": "Hello", "lastAnswer": "Hi"},
        format="json",
    )
    state = candidate.get("/api/v1/ezyai/sessions/state/")
    assert state.status_code == status.HTTP_200_OK
    data = state.json()["data"]
    assert data["activeSessionId"] == session["id"]
    assert data["sessions"][0]["transcript"][0]["text"] == "Hello"
    assert data["sessions"][0]["lastAnswer"] == "Hi"
    assert "updatedAt" in data
    assert data["prefs"]["model"] == "gpt-4o"


@pytest.mark.django_db
def test_patch_preserves_transcript_unless_explicit(candidate):
    session = _create_session(candidate)
    candidate.post(
        f"/api/v1/ezyai/sessions/{session['id']}/transcript/",
        {"lines": [{"t": 1, "text": "Keep me", "source": "mic"}]},
        format="json",
    )
    patched = candidate.patch(
        f"/api/v1/ezyai/sessions/{session['id']}/",
        {"guidance": "Updated guidance"},
        format="json",
    )
    assert patched.json()["data"]["transcript"][0]["text"] == "Keep me"
    prefs = candidate.get("/api/v1/ezyai/preferences/")
    assert prefs.json()["data"]["guidance"] == "Updated guidance"
