# Round 7 Assessment API Documentation

All 16 endpoints are registered in `backend/routes/assessments.py` under `/api/v1` and validated in `docs/round5/backend/openapi.json` (`96` total operations):

- **Question Bank:** `POST /api/v1/question-bank` (admin), `GET /api/v1/question-bank` (admin/internal service), `PATCH /api/v1/question-bank/<question_id>` (admin)
- **Assessments:** `POST /api/v1/assessments` (admin), `GET /api/v1/assessments` (auth), `GET /api/v1/assessments/<assessment_id>` (auth), `PATCH /api/v1/assessments/<assessment_id>` (admin)
- **Attempts & Answers:** `POST /api/v1/assessments/<assessment_id>/attempts`, `POST /api/v1/assessments/attempts/<attempt_id>/answers`, `POST /api/v1/assessments/attempts/<attempt_id>/submit`
- **Evaluation & Results:** `POST /api/v1/assessments/attempts/<attempt_id>/evaluate` (admin/internal service), `POST /api/v1/assessments/attempts/<attempt_id>/publish` (admin), `GET /api/v1/assessments/attempts/<attempt_id>/result`
- **Reviews & Analytics:** `POST /api/v1/assessments/attempts/<attempt_id>/reviews`, `PATCH /api/v1/assessments/reviews/<review_id>` (admin), `GET /api/v1/assessments/<assessment_id>/analytics` (admin/internal service)
