"""Tests for the AI CV Builder Flask application."""
import json
import pytest
from unittest.mock import patch, MagicMock
from app import app, ALLOWED_USERS, _build_basic_cv


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret"
    with app.test_client() as c:
        yield c


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------

class TestAllowedUsers:
    def test_allowed_users_set(self):
        assert ALLOWED_USERS == {"sehdevsahil11", "Soudeh-gr", "Sonia-762025"}

    def test_all_expected_users_present(self):
        for user in ("sehdevsahil11", "Soudeh-gr", "Sonia-762025"):
            assert user in ALLOWED_USERS

    def test_unknown_user_not_allowed(self):
        assert "unknown_user" not in ALLOWED_USERS


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------

class TestIndexRoute:
    def test_index_redirects_to_builder_when_logged_in(self, client):
        with client.session_transaction() as sess:
            sess["github_user"] = "sehdevsahil11"
        response = client.get("/")
        assert response.status_code == 302
        assert "/cv-builder" in response.headers["Location"]

    def test_index_renders_login_page_when_not_logged_in(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert b"Sign in with GitHub" in response.data

    def test_login_route_without_client_id(self, client):
        with patch.dict("os.environ", {"GITHUB_CLIENT_ID": ""}):
            response = client.get("/login")
            assert response.status_code == 302  # redirects back to index with flash


# ---------------------------------------------------------------------------
# OAuth callback
# ---------------------------------------------------------------------------

class TestOAuthCallback:
    def test_callback_without_code_redirects(self, client):
        response = client.get("/callback")
        assert response.status_code == 302

    def test_callback_denies_unlisted_user(self, client):
        fake_token_resp = MagicMock()
        fake_token_resp.json.return_value = {"access_token": "fake-token"}

        fake_user_resp = MagicMock()
        fake_user_resp.status_code = 200
        fake_user_resp.json.return_value = {"login": "intruder", "name": "Intruder", "avatar_url": ""}

        with patch("requests.post", return_value=fake_token_resp), \
             patch("requests.get", return_value=fake_user_resp), \
             patch.dict("os.environ", {"GITHUB_CLIENT_ID": "id", "GITHUB_CLIENT_SECRET": "secret"}):
            response = client.get("/callback?code=abc")
        assert response.status_code == 302
        assert "/cv-builder" not in response.headers.get("Location", "")

    def test_callback_grants_access_to_allowed_user(self, client):
        fake_token_resp = MagicMock()
        fake_token_resp.json.return_value = {"access_token": "fake-token"}

        fake_user_resp = MagicMock()
        fake_user_resp.status_code = 200
        fake_user_resp.json.return_value = {
            "login": "sehdevsahil11",
            "name": "Sahil",
            "avatar_url": "https://example.com/avatar.png",
        }

        with patch("requests.post", return_value=fake_token_resp), \
             patch("requests.get", return_value=fake_user_resp), \
             patch.dict("os.environ", {"GITHUB_CLIENT_ID": "id", "GITHUB_CLIENT_SECRET": "secret"}):
            response = client.get("/callback?code=abc")

        assert response.status_code == 302
        assert "/cv-builder" in response.headers["Location"]

    def test_callback_sets_session_for_allowed_user(self, client):
        fake_token_resp = MagicMock()
        fake_token_resp.json.return_value = {"access_token": "fake-token"}

        fake_user_resp = MagicMock()
        fake_user_resp.status_code = 200
        fake_user_resp.json.return_value = {
            "login": "Soudeh-gr",
            "name": "Soudeh",
            "avatar_url": "https://example.com/avatar.png",
        }

        with patch("requests.post", return_value=fake_token_resp), \
             patch("requests.get", return_value=fake_user_resp), \
             patch.dict("os.environ", {"GITHUB_CLIENT_ID": "id", "GITHUB_CLIENT_SECRET": "secret"}):
            client.get("/callback?code=abc")

        with client.session_transaction() as sess:
            assert sess["github_user"] == "Soudeh-gr"
            assert sess["github_name"] == "Soudeh"


# ---------------------------------------------------------------------------
# Protected routes
# ---------------------------------------------------------------------------

class TestProtectedRoutes:
    def test_cv_builder_requires_login(self, client):
        response = client.get("/cv-builder")
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]

    def test_cv_builder_accessible_when_logged_in(self, client):
        with client.session_transaction() as sess:
            sess["github_user"] = "Sonia-762025"
            sess["github_name"] = "Sonia"
            sess["github_avatar"] = ""
        response = client.get("/cv-builder")
        assert response.status_code == 200
        assert b"Build Your CV" in response.data

    def test_generate_cv_requires_login(self, client):
        response = client.post("/generate-cv", json={"full_name": "Test", "job_title": "Dev"})
        assert response.status_code == 302

    def test_generate_cv_without_name_returns_400(self, client):
        with client.session_transaction() as sess:
            sess["github_user"] = "sehdevsahil11"
        response = client.post("/generate-cv", json={"job_title": "Engineer"})
        assert response.status_code == 400
        data = response.get_json()
        assert "error" in data

    def test_generate_cv_without_job_title_returns_400(self, client):
        with client.session_transaction() as sess:
            sess["github_user"] = "sehdevsahil11"
        response = client.post("/generate-cv", json={"full_name": "Jane Smith"})
        assert response.status_code == 400

    def test_generate_cv_basic_fallback(self, client):
        with client.session_transaction() as sess:
            sess["github_user"] = "sehdevsahil11"
        with patch.dict("os.environ", {"OPENAI_API_KEY": ""}):
            response = client.post("/generate-cv", json={
                "full_name": "Jane Smith",
                "job_title": "Software Engineer",
                "summary": "Experienced developer",
                "experience": "5 years at Acme Corp",
                "education": "BSc Computer Science",
                "skills": "Python, Flask",
            })
        assert response.status_code == 200
        data = response.get_json()
        assert "cv" in data
        assert "Jane Smith" in data["cv"]
        assert "Software Engineer" in data["cv"]


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

class TestLogout:
    def test_logout_clears_session(self, client):
        with client.session_transaction() as sess:
            sess["github_user"] = "sehdevsahil11"
        client.get("/logout")
        with client.session_transaction() as sess:
            assert "github_user" not in sess

    def test_logout_redirects_to_index(self, client):
        response = client.get("/logout")
        assert response.status_code == 302
        assert "/" in response.headers["Location"]


# ---------------------------------------------------------------------------
# Helper function
# ---------------------------------------------------------------------------

class TestBuildBasicCv:
    def test_includes_name_and_title(self):
        cv = _build_basic_cv("Alice", "Data Scientist", "", "", "", "")
        assert "Alice" in cv
        assert "Data Scientist" in cv

    def test_includes_all_sections(self):
        cv = _build_basic_cv("Bob", "PM", "summary text", "exp text", "edu text", "skill text")
        assert "PROFESSIONAL SUMMARY" in cv
        assert "WORK EXPERIENCE" in cv
        assert "EDUCATION" in cv
        assert "SKILLS" in cv

    def test_omits_empty_sections(self):
        cv = _build_basic_cv("Carol", "Designer", "", "", "", "")
        assert "PROFESSIONAL SUMMARY" not in cv
        assert "WORK EXPERIENCE" not in cv
