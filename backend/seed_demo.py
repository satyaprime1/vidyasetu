"""Idempotent database initialization and demo seed script for VidyaSetu."""

from pathlib import Path
import json
import sys

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
for path_str in (str(BACKEND_DIR), str(REPO_ROOT)):
    if path_str not in sys.path:
        sys.path.insert(0, path_str)

from config import Config  # noqa: E402
from database import db_transaction, init_db  # noqa: E402
from services.auth_service import (  # noqa: E402
    create_enrollment_token,
    enroll_with_token,
)

DEMO_STUDENT_PROFILE = {
    "student_id": "stu-ananya-01",
    "username": "ananya",
    "password": "vidyasetu123",
    "name": "Ananya Reddy",
    "grade": "Class 8",
    "school": "ZPHS Madhapur",
    "role": "student",
}

DEMO_LESSONS = [
    {
        "lesson_code": "SCI-8-01",
        "subject": "Science",
        "grade": "Class 8",
        "title": "Force and Pressure",
        "telugu_title": "బలం మరియు పీడనం",
        "summary": "Understand push and pull forces, contact vs non-contact forces, and how pressure depends on area.",
        "content_en": (
            "A force is a push or pull acting on an object resulting from its interaction with another object. "
            "Contact forces include muscular force and friction, while non-contact forces include gravitational, "
            "magnetic, and electrostatic forces. Pressure is defined as force per unit area (P = F / A). "
            "Smaller contact area produces higher pressure for the same applied force."
        ),
        "content_te": (
            "ఒక వస్తువుపై మరో వస్తువుతో జరిగే పరస్పర చర్య వల్ల కలిగే తోపు లేదా లాగుడును బలం (Force) అంటారు. "
            "స్పర్శ బలాల్లో కండర బలం, ఘర్షణ బలం ఉంటాయి. అస్పర్శ బలాల్లో గురుత్వాకర్షణ, అయస్కాంత, స్థిరవిద్యుత్ బలాలు ఉంటాయి. "
            "ప్రమాణ వైశాల్యంపై పనిచేసే బలాన్ని పీడనం (Pressure = బలం / వైశాల్యం) అంటారు."
        ),
        "quiz": {
            "title": "Force and Pressure Quick Check",
            "questions": [
                {
                    "question_text": "What is the SI unit of pressure?",
                    "options": ["Newton", "Pascal", "Joule", "Watt"],
                    "correct_option": "Pascal",
                    "explanation": "Pressure is force per unit area (N/m^2), which is called Pascal (Pa).",
                },
                {
                    "question_text": "Which of the following is a non-contact force?",
                    "options": ["Friction", "Muscular force", "Gravitational force", "Tension"],
                    "correct_option": "Gravitational force",
                    "explanation": "Gravity acts between objects without physical contact.",
                },
            ],
        },
    },
    {
        "lesson_code": "SCI-8-02",
        "subject": "Science",
        "grade": "Class 8",
        "title": "Light and Reflection",
        "telugu_title": "కాంతి మరియు పరావర్తనం",
        "summary": "Explore laws of reflection, regular vs diffused reflection, and how plane mirrors form images.",
        "content_en": (
            "Light enables us to see objects when it reflects off their surfaces into our eyes. "
            "According to the laws of reflection, the angle of incidence is always equal to the angle of reflection, "
            "and the incident ray, normal, and reflected ray all lie in the same plane. "
            "A plane mirror forms a virtual, upright, and laterally inverted image of the same size."
        ),
        "content_te": (
            "వస్తువులపై పడిన కాంతి పరావర్తనం చెంది మన కంటిని చేరినప్పుడు మనం వాటిని చూడగలుగుతాము. "
            "పరావర్తన నియమాల ప్రకారం పతన కోణం ఎల్లప్పుడూ పరావర్తన కోణానికి సమానంగా ఉంటుంది. "
            "సమతల దర్పణం నిటారుగా, మిథ్యా ప్రతిబింబాన్ని మరియు పార్శ్వ విలోమంతో సమాన పరిమాణంలో ఏర్పరుస్తుంది."
        ),
        "quiz": {
            "title": "Light and Reflection Quick Check",
            "questions": [
                {
                    "question_text": "If the angle of incidence is 35 degrees, what is the angle of reflection?",
                    "options": ["35 degrees", "55 degrees", "70 degrees", "90 degrees"],
                    "correct_option": "35 degrees",
                    "explanation": "By the law of reflection, angle of incidence equals angle of reflection.",
                },
                {
                    "question_text": "What kind of image is formed by a plane mirror?",
                    "options": [
                        "Real and inverted",
                        "Virtual and upright",
                        "Real and magnified",
                        "Virtual and diminished",
                    ],
                    "correct_option": "Virtual and upright",
                    "explanation": "A plane mirror always produces a virtual, upright image of the same size.",
                },
            ],
        },
    },
    {
        "lesson_code": "MAT-8-01",
        "subject": "Mathematics",
        "grade": "Class 8",
        "title": "Linear Equations in One Variable",
        "telugu_title": "ఒక చరరాశిలో రేఖీయ సమీకరణాలు",
        "summary": "Learn how to form and solve linear equations of the form ax + b = c using transposition.",
        "content_en": (
            "A linear equation in one variable contains only one variable with highest power 1, such as 2x + 5 = 13. "
            "To solve it, perform the same operation on both sides or transpose terms across the equals sign "
            "by reversing their sign. Always substitute your solution back into the original equation to verify."
        ),
        "content_te": (
            "ఒక చరరాశిలో గరిష్ట ఘాతం 1 ఉండే సమీకరణాన్ని రేఖీయ సమీకరణం అంటారు (ఉదా: 2x + 5 = 13). "
            "దీనిని సాధించడానికి రెండు వైపులా సమానమైన గణిత ప్రక్రియలు చేయాలి లేదా పదాలను గుర్తు మార్చి అవతలి వైపుకు పంపాలి. "
            "వచ్చిన విలువను మళ్ళీ సమీకరణంలో ప్రతిక్షేపించి సరిచూసుకోవాలి."
        ),
        "quiz": None,
    },
    {
        "lesson_code": "SOC-8-01",
        "subject": "Social Studies",
        "grade": "Class 8",
        "title": "Reading and Making Maps",
        "telugu_title": "పటాల అధ్యయనం మరియు తయారీ",
        "summary": "Understand map scale, conventional symbols, contour lines, and thematic maps.",
        "content_en": (
            "Maps represent the Earth's surface on a flat sheet using a chosen scale, direction, and symbols. "
            "Physical maps show landforms like mountains and rivers, while thematic maps show rainfall, "
            "population, or crops. Contour lines connect places of equal height above sea level."
        ),
        "content_te": (
            "భూమి ఉపరితలాన్ని స్కేలు, దిక్కులు మరియు సంకేతాల సహాయంతో కాగితంపై చూపే చిత్రాన్ని పటం (Map) అంటారు. "
            "భౌతిక పటాలు పర్వతాలు, నదులను చూపుతాయి; విషయాత్మక పటాలు వర్షపాతం, జనాభా, పంటలను చూపుతాయి. "
            "సముద్ర మట్టం నుండి సమాన ఎత్తు ఉన్న ప్రదేశాలను కలిపే రేఖలను సమోన్నత రేఖలు (Contour lines) అంటారు."
        ),
        "quiz": None,
    },
]


def seed_demo_data(db_path=None):
    """Initialize SQLite schema and idempotently seed Class 8 lessons and demo student."""
    target_db = db_path or Config.DATABASE_PATH
    init_db(target_db)

    lessons_seeded = 0
    student_created = False

    with db_transaction(target_db, immediate=True) as conn:
        lesson_count = conn.execute("SELECT COUNT(*) AS cnt FROM lessons;").fetchone()["cnt"]
        if lesson_count == 0:
            for item in DEMO_LESSONS:
                cursor = conn.execute(
                    """
                    INSERT INTO lessons (
                        lesson_code, subject, grade, title, telugu_title, summary, content_en, content_te, version
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1);
                    """,
                    (
                        item["lesson_code"],
                        item["subject"],
                        item["grade"],
                        item["title"],
                        item["telugu_title"],
                        item["summary"],
                        item["content_en"],
                        item["content_te"],
                    ),
                )
                lesson_id = cursor.lastrowid
                lessons_seeded += 1

                quiz_def = item.get("quiz")
                if quiz_def:
                    quiz_cursor = conn.execute(
                        "INSERT INTO quizzes (lesson_id, title) VALUES (?, ?);",
                        (lesson_id, quiz_def["title"]),
                    )
                    quiz_id = quiz_cursor.lastrowid
                    for q in quiz_def["questions"]:
                        conn.execute(
                            """
                            INSERT INTO quiz_questions (
                                quiz_id, question_text, options_json, correct_option, explanation
                            )
                            VALUES (?, ?, ?, ?, ?);
                            """,
                            (
                                quiz_id,
                                q["question_text"],
                                json.dumps(q["options"]),
                                q["correct_option"],
                                q["explanation"],
                            ),
                        )

        existing_user = conn.execute(
            "SELECT id FROM auth_accounts WHERE username = ?;",
            (DEMO_STUDENT_PROFILE["username"],),
        ).fetchone()

    if existing_user is None:
        token_info = create_enrollment_token(
            target_db,
            student_id=DEMO_STUDENT_PROFILE["student_id"],
            role=DEMO_STUDENT_PROFILE["role"],
            ttl_hours=24,
        )
        enroll_with_token(
            target_db,
            enrollment_token=token_info["enrollment_token"],
            username=DEMO_STUDENT_PROFILE["username"],
            password=DEMO_STUDENT_PROFILE["password"],
        )
        student_created = True

    # Seed sample progress & quiz attempt for recommendations if student has none yet
    with db_transaction(target_db, immediate=True) as conn:
        progress_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM learning_progress WHERE student_id = ?;",
            (DEMO_STUDENT_PROFILE["student_id"],),
        ).fetchone()["cnt"]
        if progress_count == 0:
            first_lesson = conn.execute(
                "SELECT id FROM lessons ORDER BY id ASC LIMIT 1;"
            ).fetchone()
            if first_lesson is not None:
                conn.execute(
                    """
                    INSERT INTO learning_progress (
                        student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id
                    )
                    VALUES (?, ?, 'in_progress', 65, CURRENT_TIMESTAMP, 'seed-prog-ananya-1');
                    """,
                    (DEMO_STUDENT_PROFILE["student_id"], first_lesson["id"]),
                )
                conn.execute(
                    """
                    INSERT INTO quiz_attempts (
                        student_id, lesson_id, score, total_questions, answers_json, sync_event_id
                    )
                    VALUES (?, ?, 1, 2, ?, 'seed-quiz-ananya-1');
                    """,
                    (
                        DEMO_STUDENT_PROFILE["student_id"],
                        first_lesson["id"],
                        json.dumps({"q1": "Newton", "q2": "Gravitational force"}),
                    ),
                )

    return {
        "database_path": str(target_db),
        "lessons_seeded": lessons_seeded,
        "student_created": student_created,
        "demo_student": {
            "student_id": DEMO_STUDENT_PROFILE["student_id"],
            "username": DEMO_STUDENT_PROFILE["username"],
            "password": DEMO_STUDENT_PROFILE["password"],
            "name": DEMO_STUDENT_PROFILE["name"],
            "grade": DEMO_STUDENT_PROFILE["grade"],
            "school": DEMO_STUDENT_PROFILE["school"],
        },
    }


if __name__ == "__main__":
    summary = seed_demo_data()
    print(json.dumps(summary, indent=2))
