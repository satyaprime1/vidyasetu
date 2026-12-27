# AI Provider & Quiz Generation Contract (Sai Harshini)

## 1. `AssistantProvider` Contract (`services/ai_provider.py` + `POST /api/assistant`)
- **Request to backend**: `POST /api/assistant` with `Authorization: Bearer <access_token>` and `{question, language? ("en"|"te"|"bilingual"), lesson_id?, subject_context?}`.
- **Provider invocation**: Backend calls `provider.generate_answer(question=..., language=..., lesson_context=..., subject_context=...)` under `AI_PROVIDER_TIMEOUT_SECONDS` and `ai_circuit_breaker`.
- **Expected provider return**: `dict` with non-empty `answer` (`str`), `language`, and `source`.
- **Error handling**:
  - No provider registered or circuit open -> `503` (`AI_PROVIDER_UNAVAILABLE`)
  - Malformed provider output or provider connection failure -> `502`
  - Timeout exceeded -> `504`
  - Rate limit exceeded -> `429`

## 2. AI-Generated Quiz Persistence (`POST /api/quiz/generate`)
- **Authentication**: Requires either `X-Internal-Service-Key: <INTERNAL_SERVICE_API_KEY>` (constant-time verified) or an `admin` Bearer token.
- **Request**: `{lesson_id, title, subject?, difficulty?, questions: [{question_text, question_type?, options, correct_option, explanation?}]}`.
- **Security**: `correct_option` is stored server-side only and omitted from quiz responses returned to students.
