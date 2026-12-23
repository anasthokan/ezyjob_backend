import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

from apps.autofill.models import AutofillProfile, CustomAnswer
from apps.documents.models import CoverLetterTemplate, Document
from apps.profiles.models import Education, Experience, Profile

User = get_user_model()

REGISTER_URL = "/api/v1/auth/register/candidate/"
PROFILE_URL = "/api/v1/profile/job-seeker/"


def _payload(**overrides):
    data = {
        "email": "zain@example.com",
        "password": "StrongPass123!",
        "firstName": "Zain",
        "lastName": "Mohammed",
        "preferredName": "Zee",
        "pronouns": "He/Him",
        "phoneCountryCode": "+1",
        "phone": "(555) 234-5678",
        "addressLine1": "123 Tech Blvd",
        "addressLine2": "Apt 4B",
        "city": "San Francisco",
        "state": "CA",
        "zip": "94105",
        "country": "United States",
        "linkedin": "https://linkedin.com/in/zain",
        "github": "https://github.com/zain",
        "portfolio": "https://zain.dev",
        "website": "https://zain.example",
        "experiences": [
            {
                "company": "",
                "title": "",
                "startDate": "",
                "endDate": "",
                "description": "",
            },
            {
                "company": "TechCorp Inc.",
                "title": "Senior Full Stack Engineer",
                "startDate": "2023-01",
                "endDate": "Present",
                "description": "Architected microservices.",
            },
        ],
        "educations": [
            {
                "school": "University of California, Berkeley",
                "degree": "B.S.",
                "fieldOfStudy": "Computer Science",
                "graduationYear": "2020",
                "gpa": "3.8",
            }
        ],
        "customQA": [
            {
                "keywords": "why do you want to work, why are you interested",
                "answer": "I want to build useful products.",
            }
        ],
        "coverLetter": "Dear Hiring Manager, I am excited to apply.",
        "workAuthorized": "yes",
        "needsSponsorship": "no",
        "willingToRelocate": "yes",
        "remoteOk": "yes",
        "over18": "yes",
        "desiredSalary": "$130,000",
        "noticePeriod": "2 weeks",
        "howHeard": "LinkedIn",
        "gender": "male",
        "raceEthnicity": "Asian",
        "veteranStatus": "no",
        "disabilityStatus": "declineToAnswer",
        "acceptedTerms": True,
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
def test_candidate_registration_saves_the_five_step_profile(api_client):
    response = api_client.post(REGISTER_URL, _payload(), format="json")

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["success"] is True
    profile = body["data"]["jobSeekerProfile"]
    assert profile["firstName"] == "Zain"
    assert profile["lastName"] == "Mohammed"
    assert profile["preferredName"] == "Zee"
    assert profile["pronouns"] == "He/Him"
    assert profile["email"] == "zain@example.com"
    assert profile["phoneCountryCode"] == "+1"
    assert profile["phone"] == "(555) 234-5678"
    assert profile["addressLine1"] == "123 Tech Blvd"
    assert profile["addressLine2"] == "Apt 4B"
    assert profile["city"] == "San Francisco"
    assert profile["state"] == "CA"
    assert profile["zip"] == "94105"
    assert profile["country"] == "United States"
    assert profile["linkedin"] == "https://linkedin.com/in/zain"
    assert profile["github"] == "https://github.com/zain"
    assert profile["portfolio"] == "https://zain.dev"
    assert profile["website"] == "https://zain.example"
    assert profile["workAuthorized"] == "yes"
    assert profile["needsSponsorship"] == "no"
    assert profile["willingToRelocate"] == "yes"
    assert profile["remoteOk"] == "yes"
    assert profile["over18"] == "yes"
    assert profile["desiredSalary"] == "$130,000"
    assert profile["noticePeriod"] == "2 weeks"
    assert profile["howHeard"] == "LinkedIn"
    assert profile["gender"] == "male"
    assert profile["raceEthnicity"] == "Asian"
    assert profile["veteranStatus"] == "no"
    assert profile["disabilityStatus"] == "declineToAnswer"
    assert profile["coverLetter"] == "Dear Hiring Manager, I am excited to apply."
    assert profile["acceptedTerms"] is True
    assert profile["registrationCompleted"] is True
    assert profile["resumeOption"] == "default"
    assert len(profile["experiences"]) == 1
    assert profile["experiences"][0]["company"] == "TechCorp Inc."
    assert profile["experiences"][0]["startDate"] == "2023-01"
    assert profile["experiences"][0]["endDate"] == "Present"
    assert profile["educations"][0]["school"] == "University of California, Berkeley"
    assert profile["educations"][0]["fieldOfStudy"] == "Computer Science"
    assert profile["educations"][0]["graduationYear"] == "2020"
    assert profile["educations"][0]["gpa"] == "3.8"
    assert profile["customQA"][0]["keywords"].startswith("why do you want to work")
    assert body["data"]["accessToken"]
    assert body["data"]["user"]["role"] == "CANDIDATE"

    user = User.objects.get(email="zain@example.com")
    saved = Profile.objects.get(user=user)
    assert saved.accepted_terms is True
    assert saved.registration_completed_at is not None
    assert user.preferences.needs_sponsorship is False
    assert user.onboarding.completed_at is not None
    experience = Experience.objects.get(user=user)
    assert experience.is_current is True
    assert experience.start_date.isoformat() == "2023-01-01"
    education = Education.objects.get(user=user)
    assert education.grade == "3.8"
    answer = CustomAnswer.objects.get(user=user)
    assert answer.category == "registration"
    assert CoverLetterTemplate.objects.filter(user=user, is_default=True).exists()
    autofill = AutofillProfile.objects.get(user=user)
    assert autofill.city == "San Francisco"
    assert autofill.region == "CA"
    assert autofill.postal_code == "94105"
    assert autofill.country == "United States"


@pytest.mark.django_db
def test_registered_profile_can_be_read_and_updated(api_client):
    registered = api_client.post(REGISTER_URL, _payload(), format="json")
    token = registered.json()["data"]["accessToken"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    fetched = api_client.get(PROFILE_URL)
    assert fetched.status_code == status.HTTP_200_OK
    assert fetched.json()["data"]["city"] == "San Francisco"
    assert fetched.json()["data"]["customQA"][0]["answer"] == "I want to build useful products."

    updated = api_client.patch(
        PROFILE_URL,
        {
            "phone": "(555) 000-1111",
            "needsSponsorship": "yes",
            "experiences": [
                {
                    "company": "Northwind",
                    "title": "Engineer",
                    "startDate": "2024-06",
                    "endDate": "2025-01",
                    "description": "Shipped the billing service.",
                }
            ],
        },
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    data = updated.json()["data"]
    assert data["phone"] == "(555) 000-1111"
    assert data["needsSponsorship"] == "yes"
    assert data["city"] == "San Francisco"
    assert len(data["experiences"]) == 1
    assert data["experiences"][0]["company"] == "Northwind"
    assert data["experiences"][0]["endDate"] == "2025-01"
    assert data["educations"][0]["gpa"] == "3.8"

    user = User.objects.get(email="zain@example.com")
    assert user.preferences.needs_sponsorship is True

    autofill = api_client.get("/api/v1/autofill/profile/")
    assert autofill.status_code == status.HTTP_200_OK
    assert autofill.json()["data"]["data"]["firstName"] == "Zain"
    assert autofill.json()["data"]["data"]["zip"] == "94105"


@pytest.mark.django_db
def test_candidate_registration_stores_resume_and_cover_letter_files(api_client):
    resume = SimpleUploadedFile(
        "Zain_Mohammed_Resume.pdf", b"%PDF-1.4 resume", content_type="application/pdf"
    )
    cover = SimpleUploadedFile(
        "cover.txt", b"Cover letter file", content_type="text/plain"
    )
    response = api_client.post(
        REGISTER_URL,
        {
            "email": "files@example.com",
            "password": "StrongPass123!",
            "firstName": "Zain",
            "lastName": "Mohammed",
            "acceptedTerms": "true",
            "phone": "(555) 234-5678",
            "coverLetter": "Text cover letter",
            "experiences": "[]",
            "resume": resume,
            "coverLetterFile": cover,
        },
        format="multipart",
    )

    assert response.status_code == status.HTTP_201_CREATED
    profile = response.json()["data"]["jobSeekerProfile"]
    assert profile["resumeOption"] == "custom"
    assert profile["resume"]["filename"] == "Zain_Mohammed_Resume.pdf"
    assert profile["resume"]["publicId"]
    assert profile["coverLetterFile"]["filename"] == "cover.txt"
    assert profile["coverLetter"] == "Text cover letter"

    user = User.objects.get(email="files@example.com")
    assert Document.objects.filter(user=user, document_type="resume", is_default=True).exists()
    assert Document.objects.filter(
        user=user, document_type="cover_letter", is_default=True
    ).exists()
    assert user.onboarding.resume_uploaded is True


@pytest.mark.django_db
def test_extended_registration_requires_terms_and_name(api_client):
    response = api_client.post(
        REGISTER_URL,
        {
            "email": "incomplete@example.com",
            "password": "StrongPass123!",
            "phone": "(555) 234-5678",
            "workAuthorized": "yes",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    fields = {item["field"] for item in response.json()["errors"]}
    assert "acceptedTerms" in fields
    assert "firstName" in fields
    assert "lastName" in fields
    assert not User.objects.filter(email="incomplete@example.com").exists()


@pytest.mark.django_db
def test_registration_rejects_unknown_work_authorization(api_client):
    response = api_client.post(
        REGISTER_URL,
        _payload(workAuthorized="maybe"),
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    fields = {item["field"] for item in response.json()["errors"]}
    assert "workAuthorized" in fields
    assert not User.objects.filter(email="zain@example.com").exists()


@pytest.mark.django_db
def test_invalid_resume_rolls_back_registration(api_client):
    resume = SimpleUploadedFile("photo.png", b"png", content_type="image/png")
    response = api_client.post(
        REGISTER_URL,
        {
            "email": "badfile@example.com",
            "password": "StrongPass123!",
            "firstName": "Zain",
            "lastName": "Mohammed",
            "acceptedTerms": "true",
            "phone": "(555) 234-5678",
            "resume": resume,
        },
        format="multipart",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert not User.objects.filter(email="badfile@example.com").exists()


@pytest.mark.django_db
def test_job_seeker_profile_requires_authentication(api_client):
    response = api_client.get(PROFILE_URL)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_plain_register_still_creates_a_candidate(api_client):
    response = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "plain@example.com",
            "password": "StrongPass123!",
            "firstName": "Pat",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    profile = response.json()["data"]["jobSeekerProfile"]
    assert profile["email"] == "plain@example.com"
    assert profile["firstName"] == "Pat"
    assert profile["registrationCompleted"] is False
    assert profile["experiences"] == []
