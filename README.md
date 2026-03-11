# AI CV Builder

GenAI Workshop AI CV Application — an AI-powered CV builder hosted on GitHub Codespaces (or any WSGI host) with GitHub OAuth access control.

## Features

- 🔐 **GitHub OAuth authentication** — only authorised users can access the app
- ✨ **AI-generated CVs** — powered by the OpenAI API (GPT-4o mini)
- 📄 **Fallback CV builder** — works without an OpenAI key using a structured template
- 🎨 **Clean, responsive UI** — mobile-friendly single-page builder

## Authorised Users

Access is restricted to the following GitHub accounts:

| GitHub username |
|-----------------|
| `sehdevsahil11` |
| `Soudeh-gr`     |
| `Sonia-762025`  |

## Quick Start (GitHub Codespaces / VS Code Online)

1. Open this repository in GitHub Codespaces — the dev container will install all dependencies automatically.
2. Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

3. [Register a GitHub OAuth App](https://github.com/settings/developers):
   - **Homepage URL**: `https://<your-codespace>.github.dev` (or `http://localhost:5000` locally)
   - **Callback URL**: `https://<your-codespace>.github.dev/callback`
4. Set `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` in `.env`.
5. (Optional) Add your `OPENAI_API_KEY` for AI-enhanced CV generation.
6. Run the app:

```bash
python app.py
```

The app will be available on port **5000** (auto-forwarded in Codespaces).

## Local Development

```bash
# 1. Create a virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env with your values

# 4. Run the development server
python app.py
```

## Running Tests

```bash
pytest tests/ -v
```

## Project Structure

```
├── app.py                  # Flask application
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .devcontainer/
│   └── devcontainer.json   # GitHub Codespaces / VS Code dev container config
├── templates/
│   ├── base.html           # Base layout
│   ├── index.html          # Landing / login page
│   └── cv_builder.html     # CV builder page
├── static/
│   └── css/
│       └── style.css       # Stylesheet
└── tests/
    └── test_app.py         # Pytest test suite
```

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `FLASK_SECRET_KEY` | Yes | Secret key for Flask sessions |
| `GITHUB_CLIENT_ID` | Yes | GitHub OAuth App client ID |
| `GITHUB_CLIENT_SECRET` | Yes | GitHub OAuth App client secret |
| `OPENAI_API_KEY` | No | OpenAI API key (enables AI CV generation) |
| `PORT` | No | Port to run on (default: `5000`) |
| `FLASK_DEBUG` | No | Set to `true` to enable debug mode |
