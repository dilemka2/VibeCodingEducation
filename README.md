# VibeCoding Education

[![CI](https://github.com/dilemka2/VibeCodingEducation/actions/workflows/ci.yml/badge.svg)](https://github.com/dilemka2/VibeCodingEducation/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57)
![Languages](https://img.shields.io/badge/Languages-EN%20%7C%20UA-555555)

**An educational and research platform exploring AI-assisted software development, vibe coding, and modern engineering practices.**

VibeCoding Education combines interactive learning with an anonymous survey of development habits. The project explores how students and developers use AI tools, verify generated code, and incorporate cloud technologies into their workflows.

## Features

- **Learning modules:** eight modules covering AI-assisted development, version control, cloud computing, Docker, CI/CD, testing, security, and collaboration.
- **Interactive practice:** module-specific exercises with immediate feedback and learning progress.
- **Developer survey:** 15 questions about programming languages, AI tools, development habits, and engineering practices.
- **Personal profile:** a concise summary of the participant's self-reported workflow.
- **Research analytics:** animated charts, aggregate statistics, student-specific filtering, and CSV export.
- **Research journey:** an interactive overview of the research methodology.
- **Bilingual interface:** Ukrainian and English, with light and dark themes.

## Research context

The project was developed in the context of software engineering education and the formation of professional competencies through cloud-based learning environments.

The survey investigates AI adoption, code verification habits, and the use of professional development tools. Participation is voluntary. Survey results are self-reported and do not constitute an objective assessment of professional competence or establish the causal effectiveness of the learning modules.

Responses are stored without requiring names or email addresses. A browser-held participant identifier supports withdrawal of a submitted response. Public analytics present aggregate results. Hosting infrastructure may maintain its own access logs.

See [research methodology](docs/RESEARCH.md) for details and limitations.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML, CSS, JavaScript |
| Backend | Python 3.12, FastAPI, Uvicorn |
| Database | SQLite |
| Testing | pytest |
| Containerization | Docker, Docker Compose |
| Continuous integration | GitHub Actions |
| Cloud development | Dev Containers / GitHub Codespaces |

## Architecture

```mermaid
flowchart LR
    U[Browser] --> F[Web interface]
    F --> A[FastAPI REST API]
    A --> C[Learning content]
    A --> D[(SQLite)]
    D --> A
    A --> F
```

## Getting started

### Local development

Requires Python 3.12 and Git. Docker is optional.

```bash
git clone https://github.com/dilemka2/VibeCodingEducation.git
cd VibeCodingEducation
```

**Windows (PowerShell):**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --reload --no-access-log
```

**Linux / macOS:**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload --no-access-log
```

Open [http://localhost:8000](http://localhost:8000). The SQLite database is initialized automatically.

### Docker

```bash
docker compose up --build
```

The application is available on port 8000. Docker Compose uses a named volume to persist data. Cloud deployments must also provide persistent storage to retain survey responses across restarts and redeployments.

## Project structure

```text
.
├── app.py                 # FastAPI application and database operations
├── survey.py              # Survey questions and response definitions
├── content.py             # Ukrainian educational content
├── content_en.py          # English educational content
├── adaptive.py            # Language-specific assessment content
├── static/                # Web interface, styles and client-side logic
├── tests/                 # Automated API tests
├── scripts/               # Technical benchmarking
├── docs/                  # Research and verification documentation
├── .devcontainer/         # Development environment configuration
├── .github/workflows/     # Continuous integration
├── Dockerfile
├── compose.yaml
└── requirements.txt
```

## Testing and continuous integration

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
node --check static/app.js
```

The JavaScript syntax check requires Node.js. GitHub Actions runs the automated tests, checks JavaScript syntax, builds the Docker image, and verifies the container's health endpoint on pushes and pull requests.

## API overview

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | Application health |
| GET | `/api/modules` | Educational modules |
| GET | `/api/survey` | Survey questions |
| POST | `/api/survey` | Submit survey responses |
| DELETE | `/api/survey/{token}` | Withdraw a response |
| GET | `/api/survey-stats` | Aggregated survey statistics |
| GET | `/api/survey-export` | Export aggregate statistics as CSV |

## Project status

Developed as an educational research project. The platform supports data collection and analysis; research findings depend on actual participant responses and should be interpreted within the limitations of the sample.
