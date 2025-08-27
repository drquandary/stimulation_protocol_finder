# Stimulation Protocol Finder

## Overview
This finder suggests stimulation protocols based on brain targets and symptoms. It returns recommended parameters and a safety checklist.

## Setup
Install dependencies using:

```bash
pip install -r requirements.txt
```

Run the development server with:

```bash
uvicorn app.main:app --reload
```

## Test Data
A sample dataset is provided in the `data` folder to help you get started with input formats. You can replace it with your own data.

## Endpoints
- GET `/api/health` : Health check
- POST `/api/safety-check` : Validate parameters; returns warnings and safety margin
- POST `/api/recommend-protocols` : Ranked protocol recommendations
- GET `/api/protocol/{id}` : Detailed protocol info
- GET `/api/search-regions?query=...` : Search target regions
- GET `/api/search-conditions?query=...` : Search clinical conditions
- GET `/api/stimulation-types` : Supported stimulation modalities
- GET `/api/safety-guidelines?stimulation_type=TMS` : Limits and guidelines
- GET `/api/export-protocol/{id}?format=json|csv` : Export protocol sheet

Example:

```bash
curl -s http://localhost:8000/api/health

curl -s -X POST http://localhost:8000/api/process \
  -H 'Content-Type: application/json' \
  -d '{"sample_id": 1, "value": 2.0}'

# Safety check example
curl -s -X POST http://localhost:8000/api/safety-check \
  -H 'Content-Type: application/json' \
  -d '{"stimulation_type":"rTMS","intensity":110,"intensity_unit":"%MST","frequency":10,"duration_per_session":20}' | jq '.safety_assessment'

# Recommend protocols
curl -s -X POST http://localhost:8000/api/recommend-protocols \
  -H 'Content-Type: application/json' \
  -d '{"clinical_condition":"Major Depressive Disorder","target_region":"Left DLPFC","stimulation_type":"rTMS","max_results":3}' | jq '.[0]'
```

## Contributor Quickstart

```bash
# 1) Create and activate a virtualenv
python3 -m venv .venv && source .venv/bin/activate

# 2) Install dependencies (prefer editable + dev extras)
pip install -U pip
pip install -e .[dev] || pip install -r requirements.txt

# 3) Run the API locally
uvicorn app.main:app --reload

# 4) Run tests and checks
pytest -q
black . && isort . && flake8 app tests && mypy app

# 5) Commit using Conventional Commits
# e.g., feat: add safety checklist
```

## API Quick Reference

- POST `/api/safety-check`: Validate parameters; returns warnings and safety margin.
- POST `/api/recommend-protocols`: Ranked protocol recommendations.
- GET `/api/protocol/{id}`: Protocol detail incl. references and safety.
- GET `/api/search-regions` | `/api/search-conditions`: Search support endpoints.
- GET `/api/safety-guidelines`: Limits and contraindications by modality.
