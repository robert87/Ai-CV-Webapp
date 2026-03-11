import os
import json
import requests
from functools import wraps
from flask import Flask, redirect, request, session, url_for, render_template, flash, jsonify
from openai import OpenAI

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(24))

# GitHub OAuth configuration
GITHUB_CLIENT_ID = os.environ.get("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.environ.get("GITHUB_CLIENT_SECRET", "")
GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_API_URL = "https://api.github.com/user"

# Allowed GitHub usernames
ALLOWED_USERS = {"sehdevsahil11", "Soudeh-gr", "Sonia-762025"}

# OpenAI client
openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "github_user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def get_github_user(access_token):
    headers = {"Authorization": f"token {access_token}"}
    response = requests.get(GITHUB_API_URL, headers=headers, timeout=10)
    if response.status_code == 200:
        return response.json()
    return None


@app.route("/")
def index():
    if "github_user" in session:
        return redirect(url_for("cv_builder"))
    return render_template("index.html")


@app.route("/login")
def login():
    if not GITHUB_CLIENT_ID:
        flash("GitHub OAuth is not configured. Please set GITHUB_CLIENT_ID.", "error")
        return redirect(url_for("index"))
    return redirect(
        f"{GITHUB_AUTHORIZE_URL}?client_id={GITHUB_CLIENT_ID}&scope=read:user"
    )


@app.route("/callback")
def callback():
    code = request.args.get("code")
    if not code:
        flash("Authorization failed. No code received.", "error")
        return redirect(url_for("index"))

    # Exchange code for access token
    token_response = requests.post(
        GITHUB_TOKEN_URL,
        data={
            "client_id": GITHUB_CLIENT_ID,
            "client_secret": GITHUB_CLIENT_SECRET,
            "code": code,
        },
        headers={"Accept": "application/json"},
        timeout=10,
    )
    token_data = token_response.json()
    access_token = token_data.get("access_token")

    if not access_token:
        flash("Failed to obtain access token.", "error")
        return redirect(url_for("index"))

    # Get GitHub user info
    user_info = get_github_user(access_token)
    if not user_info:
        flash("Failed to retrieve user information.", "error")
        return redirect(url_for("index"))

    username = user_info.get("login", "")
    if username not in ALLOWED_USERS:
        flash(f"Access denied. GitHub user '{username}' is not authorized to use this application.", "error")
        return redirect(url_for("index"))

    session["github_user"] = username
    session["github_name"] = user_info.get("name") or username
    session["github_avatar"] = user_info.get("avatar_url", "")
    return redirect(url_for("cv_builder"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/cv-builder")
@login_required
def cv_builder():
    return render_template("cv_builder.html",
                           username=session.get("github_user"),
                           name=session.get("github_name"),
                           avatar=session.get("github_avatar"))


@app.route("/generate-cv", methods=["POST"])
@login_required
def generate_cv():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    full_name = data.get("full_name", "").strip()
    job_title = data.get("job_title", "").strip()
    summary = data.get("summary", "").strip()
    experience = data.get("experience", "").strip()
    education = data.get("education", "").strip()
    skills = data.get("skills", "").strip()

    if not full_name or not job_title:
        return jsonify({"error": "Name and job title are required"}), 400

    openai_api_key = os.environ.get("OPENAI_API_KEY", "")
    if not openai_api_key:
        # Return a structured CV without AI enhancement when no key is set
        cv_content = _build_basic_cv(full_name, job_title, summary, experience, education, skills)
        return jsonify({"cv": cv_content})

    prompt = f"""You are a professional CV writer. Create a polished, professional CV for the following person.
Format it clearly with proper sections. Use the information provided and enhance it professionally.

Name: {full_name}
Target Job Title: {job_title}
Professional Summary: {summary}
Work Experience: {experience}
Education: {education}
Skills: {skills}

Generate a complete, well-structured CV in plain text format with clear section headers."""

    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert CV writer who creates professional, ATS-friendly CVs."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500,
            temperature=0.7,
        )
        cv_content = response.choices[0].message.content
    except Exception as e:
        app.logger.error("OpenAI API error: %s", e)
        cv_content = _build_basic_cv(full_name, job_title, summary, experience, education, skills)

    return jsonify({"cv": cv_content})


def _build_basic_cv(full_name, job_title, summary, experience, education, skills):
    lines = [full_name, job_title, "=" * len(full_name), ""]
    if summary:
        lines += ["PROFESSIONAL SUMMARY", "-" * 20, summary, ""]
    if experience:
        lines += ["WORK EXPERIENCE", "-" * 20, experience, ""]
    if education:
        lines += ["EDUCATION", "-" * 20, education, ""]
    if skills:
        lines += ["SKILLS", "-" * 20, skills, ""]
    return "\n".join(lines)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
