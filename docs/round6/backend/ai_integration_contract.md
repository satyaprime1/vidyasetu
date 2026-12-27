# Round 6 AI Backend Integration Contract (Sai Harshini)

## Student Context Interface (`GET /api/assistant/context/<student_id>`)
- **Authorization**: Owning student Bearer token, `admin` Bearer token, or `X-Internal-Service-Key: <INTERNAL_SERVICE_API_KEY>`.
- **Optional Query**: `?lesson_id=<int>`.
- **Response (`200`)**:
```json
{
  "status": "success",
  "context": {
    "student_id": "stu_101",
    "lesson_context": {"id": 1, "title": "Force", "subject": "Science"},
    "lesson_summary": {"completed_lessons": 1, "completion_rate_percent": 50.0},
    "quiz_summary": {"attempts_count": 2, "average_score_percent": 75.0},
    "topic_strengths": ["Science"],
    "topic_weaknesses": [],
    "recommendations": [],
    "learning_risk": {"risk_level": "Low", "insufficient_data": false, "needs_support": false, "indicators": []},
    "recent_activity_items": []
  }
}
```
- **Security**: Never exposes `correct_option`, `password_hash`, or bearer tokens.
- **Assistant Execution (`POST /api/assistant`)**: Preserved intact with circuit breaker, semaphore concurrency, and timeout handling.
