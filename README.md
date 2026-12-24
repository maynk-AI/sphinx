# SPHINX

SPHINX is an AI-powered technical interview practice platform that uses your GitHub repositories to create interview questions based on your actual code.

Instead of practising with random questions, you can connect your GitHub account, select a repository and take an interview based on the technologies, code structure and implementation found in that project.

The platform also evaluates your answers, provides feedback and helps you understand where you can improve.

## What it does

- **GitHub login:** Sign in using your GitHub account.
- **Repository access:** Connect a GitHub App installation and choose repositories you want to practise with.
- **Code analysis:** Reads supported source files, processes them and stores relevant code chunks.
- **Interview generation:** Creates technical questions using your repository as context.
- **Answer evaluation:** Evaluates your answers against a scoring rubric and provides feedback.
- **Follow-up questions:** Generates follow-up questions based on your answers.
- **Interview reports:** Review your scores, feedback and previous interview sessions.

## Tech Stack

**Frontend**
- Next.js 16
- React 19
- TypeScript
- Tailwind CSS
- Radix UI

**Backend**
- Python
- FastAPI
- SQLAlchemy
- Alembic
- Pydantic

**Database and Authentication**
- PostgreSQL
- Auth.js (GitHub OAuth)
- GitHub App

**AI**
- Hugging Face Inference API
- OpenAI-compatible API integration

## Project Structure

```text
sphinx/
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   └── requirements.txt
│
├── src/
│   ├── app/
│   │   ├── (auth)/
│   │   ├── (dashboard)/
│   │   ├── api/
│   │   └── github/
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   └── types/
│
├── public/
├── package.json
├── pnpm-lock.yaml
└── README.md
```

## Getting Started

### Prerequisites

Make sure you have the following installed:

- Node.js
- pnpm
- Python
- PostgreSQL

You will also need:
- A GitHub OAuth application.
- A GitHub App with the required repository permissions.
- A Hugging Face API token.
- A PostgreSQL database.

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd sphinx
```

### 2. Install frontend dependencies

```bash
pnpm install
```

### 3. Set up the backend

Create and activate a Python virtual environment:

```bash
cd backend

python3 -m venv .venv

source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create `.env.local` in the project root for frontend configuration.

Create `.env` inside the `backend` directory for backend configuration.

The required variables include:

**Frontend (`.env.local`)**

```env
AUTH_SECRET=
AUTH_GITHUB_ID=
AUTH_GITHUB_SECRET=
BACKEND_URL=http://127.0.0.1:8000
SERVICE_TOKEN_SECRET=
GITHUB_APP_SLUG=
```

**Backend (`backend/.env`)**

```env
DATABASE_URL=
DIRECT_URL=
SERVICE_TOKEN_SECRET=
GITHUB_APP_ID=
GITHUB_APP_PRIVATE_KEY_PATH=
HF_TOKEN=
SPHINX_MODEL=
```

Use your own credentials and configuration values. Never commit these files or share their contents publicly.

The frontend and backend must use the same `SERVICE_TOKEN_SECRET`.

In the GitHub App settings, set the **Setup URL** to the deployed SPHINX
`/github/callback` route and enable **Redirect on update**. SPHINX saves the
installation-to-user association only after GitHub redirects to this route
with a valid `state` and `installation_id`. The GitHub installation settings
page by itself does not create that association. Keep the GitHub App's
permissions unchanged when configuring this URL.

### 5. Run database migrations

From the backend directory:

```bash
.venv/bin/python -m alembic upgrade head
```

To check the current migration:

```bash
.venv/bin/python -m alembic current
```

### 6. Start the application

Open two terminal windows.

**Terminal 1 — Frontend**

From the project root:

```bash
pnpm dev
```

**Terminal 2 — Backend**

From the project root:

```bash
cd backend

.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The application will be available at:

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Login | http://localhost:3000/login |
| Backend | http://127.0.0.1:8000 |
| API documentation | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/health |

## How the application works

1. Sign in using GitHub.
2. Connect your GitHub App installation.
3. Select a repository you want to practise with.
4. SPHINX reads and processes supported source files.
5. Start an interview by selecting the difficulty and number of questions.
6. Answer the generated questions.
7. Receive AI-generated feedback and scores.
8. Complete the interview and review your results.

## Development

Useful commands:

**Frontend**

```bash
pnpm dev
pnpm lint
pnpm build
pnpm start
```

**Backend**

```bash
.venv/bin/python -m uvicorn app.main:app --reload
.venv/bin/python -m alembic current
.venv/bin/python -m alembic upgrade head
```

## Current Status

SPHINX is under active development.

The main application flows have been implemented, including GitHub integration, repository processing, interview generation, answer evaluation and interview history.

The project is currently going through functional testing. External integrations and complete end-to-end workflows are still being verified.

## Note

This project is being built to make technical interview preparation more practical by connecting interview questions to code that developers have actually written.
