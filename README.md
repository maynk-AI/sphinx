SPHINX

AI-powered technical interview practice using your actual GitHub code.

SPHINX is an AI-powered technical interview practice platform that generates technical questions from your GitHub repositories.

Instead of practising with generic interview questions, connect your GitHub account, select a repository and practise with questions grounded in your actual codebase, technologies, architecture and implementation decisions.

SPHINX also evaluates your answers, provides structured feedback, generates follow-up questions and maintains interview reports so you can track your progress.

Features

GitHub Authentication: Sign in securely using your GitHub account.

GitHub App Integration: Connect repository access through a GitHub App installation.

Repository Selection: Choose repositories that you want to use for interview preparation.

Code Analysis: Fetches and processes supported source files while filtering unsupported and sensitive content.

Context-Aware Questions: Generates technical interview questions using relevant code chunks from your selected repository.

Configurable Interviews: Choose the difficulty level and number of questions.

AI Answer Evaluation: Evaluates responses using a structured scoring approach and provides actionable feedback.

Follow-up Questions: Generates follow-up questions based on previous answers.

Interview Reports: Review interview scores, feedback and previous sessions.

Background Processing: Handles repository synchronization and interview generation asynchronously.

Tech Stack

Frontend

Next.js 16 (App Router)

React 19

TypeScript

Tailwind CSS

Radix UI

Backend

Python 3.14

FastAPI

SQLAlchemy

Alembic

Pydantic

Uvicorn

Database and Authentication

PostgreSQL

Neon PostgreSQL

Auth.js v5

GitHub OAuth

GitHub App

AI Integration

Google Gemini API

OpenAI-compatible API integration

Structured AI responses and validation

Architecture

SPHINX uses a separate frontend and backend architecture.

                  User
                   |
                   v
          Next.js Frontend
             (Vercel)
                   |
                   v
            FastAPI Backend
             (Python)
                   |
          +--------+--------+
          |        |        |
          v        v        v
       GitHub    Gemini   PostgreSQL
        App       API       (Neon)
          |
          v
    Repository Access
          |
          v
    Code Processing
          |
          v
    Chunk Storage

Repository synchronization and interview generation use background processing so longer operations do not need to block the frontend request.

Project Structure

sphinx/
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   ├── requirements.txt
│   └── alembic.ini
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

Getting Started

Prerequisites

Install the following:

Node.js

pnpm

Python 3.14

PostgreSQL database (or a hosted Neon PostgreSQL instance)

You will also need:

A GitHub OAuth application.

A GitHub App with the required repository permissions.

A Google Gemini API key.

A PostgreSQL database.

1. Clone the repository

git clone <YOUR_GITHUB_REPOSITORY_URL>
cd sphinx

2. Install frontend dependencies

From the project root:

pnpm install

3. Set up the backend

Navigate to the backend directory:

cd backend

Create a virtual environment:

python3 -m venv .venv

Activate it:

source .venv/bin/activate

Install dependencies:

pip install -r requirements.txt

Return to the project root when required:

cd ..

4. Configure environment variables

SPHINX uses separate environment configuration for the frontend and backend.

Create the following files:

.env.local in the project root.

.env inside the backend/ directory.

Frontend — .env.local

AUTH_SECRET=
AUTH_GITHUB_ID=
AUTH_GITHUB_SECRET=

BACKEND_URL=http://127.0.0.1:8000

SERVICE_TOKEN_SECRET=
GITHUB_APP_SLUG=

Backend — backend/.env

DATABASE_URL=
DIRECT_URL=

SERVICE_TOKEN_SECRET=

GITHUB_APP_ID=
GITHUB_APP_PRIVATE_KEY_PATH=

GEMINI_API_KEY=
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
GEMINI_MODEL=gemini-3.8-flash
GEMINI_FALLBACK_MODEL=gemini-3.1-flash-lite

Important:

Use the actual variable names and defaults defined by the current application settings.

The frontend and backend must use the same SERVICE_TOKEN_SECRET.

Configure the GitHub App private key using a secure local file path during development.

For hosted deployment, configure the private key using the hosting provider's secure secret mechanism and an appropriate file-access strategy.

Never commit .env or .env.local files.

Never expose API keys, OAuth secrets or private keys in frontend code.

5. Configure GitHub OAuth and GitHub App

SPHINX uses GitHub OAuth for authentication and a GitHub App for repository access.

GitHub OAuth application

Configure the OAuth application's authorization callback URL to match the Auth.js GitHub provider callback route.

For local development, the callback is generally:

http://localhost:3000/api/auth/callback/github

For production, replace the local origin with your deployed frontend origin.

GitHub App

Configure the GitHub App with the required repository permissions.

The Setup URL should point to the SPHINX GitHub installation callback:

http://localhost:3000/github/callback

Enable Redirect on update.

SPHINX uses the installation callback to associate a GitHub App installation with the authenticated user. The installation settings page alone does not create this application-level association.

Keep the configured repository permissions unchanged unless the application implementation explicitly requires a permission update.

6. Configure the database

Set your PostgreSQL connection strings in backend/.env.

DATABASE_URL: Application database connection, preferably using the Neon pooled connection.

DIRECT_URL: Direct database connection for migration operations.

Run migrations from the backend directory:

cd backend

Apply migrations:

.venv/bin/python -m alembic upgrade head

Check the current migration:

.venv/bin/python -m alembic current

7. Start the application locally

Open two terminal windows.

Terminal 1 — Frontend

From the project root:

pnpm dev

Terminal 2 — Backend

From the project root:

cd backend

.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

The application will be available at:

Service

URL

Frontend

http://localhost:3000

Login

http://localhost:3000/login

Backend

http://127.0.0.1:8000

API documentation

http://127.0.0.1:8000/docs

Health check

http://127.0.0.1:8000/health

How SPHINX Works

1. Authentication

Users sign in through GitHub OAuth.

2. Repository Access

Users connect their GitHub App installation and select an accessible repository.

3. Repository Processing

SPHINX retrieves supported source files, filters unsupported and sensitive content, parses the code and stores relevant code chunks.

4. Interview Configuration

Users select a repository, difficulty level and number of questions.

5. Question Generation

The backend uses repository context and Gemini to generate technical interview questions.

6. Answer Evaluation

User responses are evaluated against a structured scoring approach. The system provides feedback and identifies areas for improvement.

7. Follow-up Questions

Follow-up questions are generated using the context of the interview and the user's previous answers.

8. Interview Reports

Users can review their completed interviews, scores and feedback through the interview history and report pages.

Testing and Verification

SPHINX includes backend tests covering important application behaviour.

Run the backend test suite:

cd backend
.venv/bin/python -m pytest tests -v

Run frontend linting:

pnpm lint

Run TypeScript checks:

pnpm exec tsc --noEmit

Create a production frontend build:

pnpm build

Check backend Python compilation:

cd backend
.venv/bin/python -m compileall -q app alembic

Development Commands

Frontend

pnpm dev
pnpm lint
pnpm exec tsc --noEmit
pnpm build
pnpm start

Backend

.venv/bin/python -m uvicorn app.main:app --reload
.venv/bin/python -m alembic current
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m pytest tests -v

Security Considerations

Repository access is handled through GitHub App permissions.

API credentials and private keys must remain server-side.

Environment files must not be committed to version control.

Repository processing filters sensitive files and embedded credential patterns.

Frontend-to-backend service authentication uses a shared service secret.

Production deployments should use HTTPS and secure environment-variable management.

Current Status

SPHINX has implemented its primary application workflows, including:

GitHub authentication and repository access.

Repository synchronization and code processing.

AI-powered interview question generation.

Answer evaluation and follow-up questions.

Interview history and reports.

The frontend lint, TypeScript checks and production build have passed. The backend test suite currently contains 13 passing tests.

The project is moving through its production deployment and end-to-end verification phase. Live production integrations, hosting configuration and deployment behaviour are still subject to verification.

Project Goal

SPHINX aims to make technical interview preparation more practical and relevant by generating questions from code developers have actually written.

Rather than relying exclusively on generic interview questions, it connects interview preparation with real-world development experience.