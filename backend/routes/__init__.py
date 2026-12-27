"""API route blueprints for VidyaSetu."""

from routes.assistant import assistant_bp
from routes.assessments import assessments_bp
from routes.auth import auth_bp
from routes.collaboration import collaboration_bp
from routes.competency_passport import competency_passport_bp
from routes.governance import governance_bp
from routes.health import health_bp
from routes.insights import insights_bp
from routes.jobs import jobs_bp
from routes.learner_evidence import learner_evidence_bp
from routes.learning_insights import learning_insights_bp
from routes.learning_journeys import learning_journeys_bp
from routes.lesson_sync import lesson_sync_bp
from routes.multimodal import multimodal_bp
from routes.lessons import lessons_bp
from routes.notes import notes_bp
from routes.notifications import notifications_bp
from routes.progress import progress_bp
from routes.quiz import quiz_bp
from routes.recommendations import recommendations_bp
from routes.revision_planning import revision_planning_bp
from routes.students import students_bp
from routes.study_plans import study_plans_bp
from routes.sync import sync_bp

ALL_BLUEPRINTS = [
    health_bp,
    auth_bp,
    students_bp,
    study_plans_bp,
    lessons_bp,
    notes_bp,
    notifications_bp,
    progress_bp,
    quiz_bp,
    sync_bp,
    lesson_sync_bp,
    insights_bp,
    learner_evidence_bp,
    learning_insights_bp,
    recommendations_bp,
    revision_planning_bp,
    assessments_bp,
    jobs_bp,
    multimodal_bp,
    governance_bp,
    learning_journeys_bp,
    competency_passport_bp,
    collaboration_bp,
    assistant_bp,
]

__all__ = [
    "ALL_BLUEPRINTS",
    "assessments_bp",
    "assistant_bp",
    "auth_bp",
    "collaboration_bp",
    "competency_passport_bp",
    "governance_bp",
    "health_bp",
    "insights_bp",
    "jobs_bp",
    "learner_evidence_bp",
    "learning_insights_bp",
    "learning_journeys_bp",
    "lesson_sync_bp",
    "lessons_bp",
    "multimodal_bp",
    "notes_bp",
    "notifications_bp",
    "progress_bp",
    "quiz_bp",
    "recommendations_bp",
    "revision_planning_bp",
    "students_bp",
    "study_plans_bp",
    "sync_bp",
]
