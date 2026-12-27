"""Feature C — Optimised Intelligent AI Module Router for VidyaSetu Round 10."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable

from ai.assessment_intelligence.question_paper_parser import parse_question_paper
from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.collaborative_learning.session_orchestrator import CollaborativeSessionManager
from ai.competency_passport.passport_engine import CompetencyPassportEngine
from ai.critical_thinking.debate_session import SocraticDebateSession
from ai.exam_intelligence.engine import ExamReadinessEngine
from ai.experiential_learning.virtual_lab_engine import run_simulation
from ai.misconceptions.corrective_explainer import generate_corrective_explanation
from ai.misconceptions.misconception_detector import detect_misconceptions
from ai.multimodal_studio.studio import AdaptiveMultimodalStudio
from ai.oral_assessment.oral_viva_engine import conduct_oral_viva_turn
from ai.project_learning.engine import ProjectMentorEngine
from ai.retention_engine.active_recall_engine import generate_active_recall_set
from ai.retention_engine.engine import RetentionIntelligenceEngine
from ai.tutor.guided_learning_engine import GuidedLearningEngine


@dataclass(frozen=True)
class ModuleCapability:
    """Standard capability and contract descriptor for an existing AI module."""

    module_id: str
    supported_actions: tuple[str, ...]
    required_context: tuple[str, ...]
    input_schema: tuple[str, ...]
    output_schema: tuple[str, ...]
    dependencies: tuple[str, ...]
    expected_failures: tuple[str, ...]
    offline_capable: bool
    timeout_seconds: float
    description: str


MODULE_CAPABILITIES: dict[str, ModuleCapability] = {
    "tutor_misconception": ModuleCapability(
        module_id="tutor_misconception",
        supported_actions=("CORRECT_MISCONCEPTION", "REEXPLAIN_CONCEPT", "STUDY_NEW_CONCEPT", "EXPLORE_ADVANCED_CONCEPT"),
        required_context=("topic",),
        input_schema=("topic", "question", "language"),
        output_schema=("response",),
        dependencies=("ai.tutor.guided_learning_engine", "ai.misconceptions"),
        expected_failures=("empty_response", "timeout"),
        offline_capable=True,
        timeout_seconds=5.0,
        description="Intelligent AI Tutor & Misconception Engine",
    ),
    "retention_revision": ModuleCapability(
        module_id="retention_revision",
        supported_actions=("COMPLETE_ACTIVE_RECALL", "REVISE_PREVIOUS_TOPIC", "PRACTISE_WEAK_TOPIC"),
        required_context=("topic",),
        input_schema=("topic", "difficulty", "limit"),
        output_schema=("questions",),
        dependencies=("ai.retention_engine",),
        expected_failures=("no_questions_for_topic",),
        offline_capable=True,
        timeout_seconds=2.0,
        description="Retention & Spaced Revision Engine",
    ),
    "exam_readiness": ModuleCapability(
        module_id="exam_readiness",
        supported_actions=("ATTEMPT_MOCK_EXAM",),
        required_context=(),
        input_schema=("preferred_language", "offline_mode"),
        output_schema=("readiness_report",),
        dependencies=("ai.exam_intelligence",),
        expected_failures=("insufficient_syllabus_data",),
        offline_capable=True,
        timeout_seconds=3.0,
        description="Exam Readiness & Mock Exam Engine",
    ),
    "virtual_lab": ModuleCapability(
        module_id="virtual_lab",
        supported_actions=("COMPLETE_VIRTUAL_EXPERIMENT",),
        required_context=("experiment_id",),
        input_schema=("experiment_id", "params"),
        output_schema=("ok", "outputs"),
        dependencies=("ai.experiential_learning.virtual_lab_engine",),
        expected_failures=("invalid_params", "unknown_experiment"),
        offline_capable=True,
        timeout_seconds=1.0,
        description="Virtual Learning Lab Simulation Engine",
    ),
    "project_mentor": ModuleCapability(
        module_id="project_mentor",
        supported_actions=("CONTINUE_PROJECT",),
        required_context=(),
        input_schema=("studied_concepts",),
        output_schema=("recommendations",),
        dependencies=("ai.project_learning",),
        expected_failures=("no_matching_projects",),
        offline_capable=True,
        timeout_seconds=2.0,
        description="Project-Based Learning Mentor Engine",
    ),
    "competency_assessment": ModuleCapability(
        module_id="competency_assessment",
        supported_actions=("COMPLETE_ORAL_ASSESSMENT", "DEVELOP_COMPETENCY"),
        required_context=("topic",),
        input_schema=("viva_question", "expected_concepts", "transcript_text"),
        output_schema=("ok",),
        dependencies=("ai.oral_assessment", "ai.competency_passport"),
        expected_failures=("missing_transcript",),
        offline_capable=True,
        timeout_seconds=3.0,
        description="Competency & Oral Assessment Engine",
    ),
    "multimodal_studio": ModuleCapability(
        module_id="multimodal_studio",
        supported_actions=("REEXPLAIN_CONCEPT", "STUDY_NEW_CONCEPT"),
        required_context=("topic", "lesson_content"),
        input_schema=("lesson_id", "title", "content", "root_concept"),
        output_schema=("ok",),
        dependencies=("ai.multimodal_studio",),
        expected_failures=("missing_lesson_content", "validation_failed"),
        offline_capable=True,
        timeout_seconds=4.0,
        description="Adaptive Multimodal Learning Studio",
    ),
    "gemini_online_tutor": ModuleCapability(
        module_id="gemini_online_tutor",
        supported_actions=("STUDY_NEW_CONCEPT", "REEXPLAIN_CONCEPT", "EXPLORE_ADVANCED_CONCEPT"),
        required_context=("topic",),
        input_schema=("topic", "question", "language"),
        output_schema=("response",),
        dependencies=("ai.gemini_service",),
        expected_failures=("API_TIMEOUT", "API_KEY_MISSING", "NETWORK_ERROR"),
        offline_capable=False,
        timeout_seconds=15.0,
        description="Online Gemini-powered Deep Explanation",
    ),
    "collaborative_learning": ModuleCapability(
        module_id="collaborative_learning",
        supported_actions=("COLLABORATIVE_LEARNING",),
        required_context=("topic", "student_records"),
        input_schema=("topic", "student_records"),
        output_schema=("ok", "sessions"),
        dependencies=("ai.collaborative_learning",),
        expected_failures=("insufficient_students",),
        offline_capable=True,
        timeout_seconds=2.0,
        description="Privacy-Preserving Collaborative Group Session Manager",
    ),
    "socratic_debate": ModuleCapability(
        module_id="socratic_debate",
        supported_actions=("SOCRATIC_DEBATE",),
        required_context=("topic",),
        input_schema=("topic", "student_argument"),
        output_schema=("topic", "prompt_info"),
        dependencies=("ai.critical_thinking",),
        expected_failures=("empty_argument",),
        offline_capable=True,
        timeout_seconds=2.0,
        description="Socratic Critical Thinking Debate Engine",
    ),
    "question_paper_parser": ModuleCapability(
        module_id="question_paper_parser",
        supported_actions=("ANALYZE_QUESTION_PAPER",),
        required_context=("paper_text",),
        input_schema=("paper_text",),
        output_schema=("questions",),
        dependencies=("ai.assessment_intelligence.question_paper_parser",),
        expected_failures=("empty_paper_text",),
        offline_capable=True,
        timeout_seconds=2.0,
        description="Question Paper Intelligence & Syllabus Classifier",
    ),
}

_TOPIC_TO_EXPERIMENT: dict[str, tuple[str, dict[str, Any]]] = {
    "Electric Current": ("ohms_law", {"voltage_v": 6.0, "resistance_ohm": 3.0}),
    "Voltage": ("ohms_law", {"voltage_v": 12.0, "resistance_ohm": 4.0}),
    "Resistance": ("series_parallel_circuits", {"voltage_v": 6.0, "r1_ohm": 2.0, "r2_ohm": 4.0, "mode": "series"}),
    "Force": ("force_motion", {"force_n": 10.0, "mass_kg": 2.0}),
    "Force and Pressure": ("force_motion", {"force_n": 15.0, "mass_kg": 3.0}),
    "Linear Equations": ("linear_function", {"m": 2.0, "x": 3.0, "c": 1.0}),
}


class IntelligentModuleRouter:
    """Routes learning actions to existing AI engines with validation, caching, and fallback."""

    def __init__(
        self,
        *,
        graph: ConceptGraph | None = None,
        tutor: GuidedLearningEngine | None = None,
        retention_engine: RetentionIntelligenceEngine | None = None,
        exam_engine: ExamReadinessEngine | None = None,
        project_engine: ProjectMentorEngine | None = None,
        multimodal_studio: AdaptiveMultimodalStudio | None = None,
        passport_engine: CompetencyPassportEngine | None = None,
    ) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        self.tutor = tutor or GuidedLearningEngine()
        self.retention_engine = retention_engine or RetentionIntelligenceEngine(graph=self.graph)
        self.exam_engine = exam_engine or ExamReadinessEngine(graph=self.graph)
        self.project_engine = project_engine or ProjectMentorEngine(graph=self.graph)
        self.multimodal_studio = multimodal_studio or AdaptiveMultimodalStudio(graph=self.graph)
        self.passport_engine = passport_engine or CompetencyPassportEngine()
        # Student-scoped cache: (student_id, module_id, action_topic) -> result
        self._call_cache: dict[tuple[str, str, str], dict[str, Any]] = {}

    def get_unavailable_modules(self, *, offline_mode: bool) -> list[str]:
        if not offline_mode:
            return []
        return sorted(mid for mid, cap in MODULE_CAPABILITIES.items() if not cap.offline_capable)

    def _validate_module_output(self, module_id: str, output: Any) -> tuple[bool, str | None]:
        if not isinstance(output, dict) or not output:
            return False, "Module output must be a non-empty dictionary."
        cap = MODULE_CAPABILITIES.get(module_id)
        if not cap:
            return True, None
        # For corrective explanation / tutor, either response or explanation/correct_concept is valid
        if module_id == "tutor_misconception":
            if any(k in output for k in ("response", "correct_concept", "explanation", "steps")):
                return True, None
            return False, "Tutor output missing response or explanation content."
        for req_key in cap.output_schema:
            if req_key not in output:
                return False, f"Module '{module_id}' output missing required key '{req_key}'."
        return True, None

    def select_module(
        self,
        action: str,
        *,
        context: dict[str, Any] | None = None,
        preferred_format: str | None = None,
        offline_mode: bool = True,
    ) -> dict[str, Any]:
        """Select the best available module for an action and explain why."""
        ctx = dict(context or {})
        pref = (preferred_format or "").lower()

        if action == "CORRECT_MISCONCEPTION":
            module_id = "tutor_misconception"
            why = "Student has an active misconception; routed to Tutor & Misconception Engine."
        elif action in {"COMPLETE_ACTIVE_RECALL", "REVISE_PREVIOUS_TOPIC", "PRACTISE_WEAK_TOPIC"}:
            module_id = "retention_revision"
            why = f"Action '{action}' targets retention/practice; routed to Retention & Revision Engine."
        elif action == "ATTEMPT_MOCK_EXAM":
            module_id = "exam_readiness"
            why = "Exam preparation requested; routed to Exam Readiness Engine."
        elif action == "COMPLETE_VIRTUAL_EXPERIMENT":
            module_id = "virtual_lab"
            why = "Hands-on concept application; routed to Virtual Learning Lab."
        elif action == "CONTINUE_PROJECT":
            module_id = "project_mentor"
            why = "Practical project milestone work; routed to Project Mentor Engine."
        elif action in {"COMPLETE_ORAL_ASSESSMENT", "DEVELOP_COMPETENCY"}:
            module_id = "competency_assessment"
            why = "Competency demonstration needed; routed to Competency & Oral Assessment Engine."
        elif action in {"REEXPLAIN_CONCEPT", "STUDY_NEW_CONCEPT"} and pref in {"visual", "audio", "multimodal"} and ctx.get("lesson_content"):
            module_id = "multimodal_studio"
            why = f"Student prefers '{pref}' format with lesson content available; routed to Multimodal Learning Studio."
        elif action == "COLLABORATIVE_LEARNING":
            module_id = "collaborative_learning"
            why = "Peer/group learning activity routed to Collaborative Session Manager."
        elif action == "SOCRATIC_DEBATE":
            module_id = "socratic_debate"
            why = "Critical thinking dialogue routed to Socratic Debate Engine."
        elif action == "ANALYZE_QUESTION_PAPER":
            module_id = "question_paper_parser"
            why = "Question paper analysis routed to Question Paper Intelligence."
        elif action in {"STUDY_NEW_CONCEPT", "REEXPLAIN_CONCEPT", "EXPLORE_ADVANCED_CONCEPT"}:
            module_id = "tutor_misconception"
            why = f"Conceptual instruction for '{action}' routed to offline-capable Intelligent AI Tutor."
        else:
            module_id = "tutor_misconception"
            why = "Deterministic fallback to offline-capable Intelligent AI Tutor."

        cap = MODULE_CAPABILITIES[module_id]
        if offline_mode and not cap.offline_capable:
            module_id = "tutor_misconception"
            cap = MODULE_CAPABILITIES[module_id]
            why = "Online module unavailable offline; deterministic fallback to local Tutor Engine."

        missing = [req for req in cap.required_context if not ctx.get(req)]
        return {
            "selected_module": module_id,
            "capability": cap.description,
            "offline_capable": cap.offline_capable,
            "available": True,
            "timeout_seconds": cap.timeout_seconds,
            "missing_context": missing,
            "why_selected": why,
        }

    def route_and_execute(
        self,
        action: str,
        *,
        topic: str | None = None,
        learner_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        offline_mode: bool = True,
        language: str = "en",
        dedupe_key: str | None = None,
        force_refresh: bool = False,
        custom_runner: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Validate availability, input & output contracts, avoid duplicates, and handle failures."""
        t0 = time.perf_counter()
        trace_id = f"route-{uuid.uuid4().hex[:8]}"
        ctx = dict(context or {})
        if topic and "topic" not in ctx:
            ctx["topic"] = topic
        if action == "COMPLETE_VIRTUAL_EXPERIMENT" and "experiment_id" not in ctx:
            exp_id, exp_params = _TOPIC_TO_EXPERIMENT.get(
                topic or "", ("ohms_law", {"voltage_v": 6.0, "resistance_ohm": 3.0})
            )
            ctx["experiment_id"] = exp_id
            ctx.setdefault("params", exp_params)

        prefs = (learner_state or {}).get("preferences", {})
        selection = self.select_module(
            action,
            context=ctx,
            preferred_format=prefs.get("preferred_format"),
            offline_mode=offline_mode,
        )
        module_id = selection["selected_module"]
        student_scope = str(dedupe_key or (learner_state or {}).get("student_id") or "anonymous")
        cache_key = (student_scope, module_id, f"{action}:{topic or ''}")

        if not force_refresh and cache_key in self._call_cache:
            cached = dict(self._call_cache[cache_key])
            cached["deduplicated"] = True
            cached["trace_id"] = trace_id
            return cached

        if selection["missing_context"] and module_id == "multimodal_studio":
            selection = self.select_module(action, context=ctx, preferred_format=None, offline_mode=offline_mode)
            module_id = selection["selected_module"]

        try:
            if custom_runner is not None:
                output = custom_runner(module_id, ctx)
            else:
                output = self._execute_module(module_id, action, ctx, learner_state, offline_mode, language)
            valid, val_err = self._validate_module_output(module_id, output)
            if not valid:
                raise ValueError(val_err or "Invalid module output")
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            result = {
                "ok": True,
                "trace_id": trace_id,
                "action": action,
                "topic": topic,
                "selected_module": module_id,
                "why_selected": selection["why_selected"],
                "fallback_used": False,
                "deduplicated": False,
                "offline_mode": offline_mode,
                "gemini_called": False,
                "latency_ms": elapsed_ms,
                "output": output,
            }
        except Exception as exc:
            fallback_output = self.tutor.guide(
                question=f"Explain {topic or 'this concept'} simply.",
                language=language,
                is_online=not offline_mode,
                lesson_content=ctx.get("lesson_content"),
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            result = {
                "ok": True,
                "trace_id": trace_id,
                "action": action,
                "topic": topic,
                "selected_module": "tutor_misconception",
                "why_selected": f"Primary module '{module_id}' failed ({type(exc).__name__}); deterministic fallback used.",
                "fallback_used": True,
                "primary_error": str(exc),
                "deduplicated": False,
                "offline_mode": offline_mode,
                "gemini_called": False,
                "latency_ms": elapsed_ms,
                "output": fallback_output,
            }

        self._call_cache[cache_key] = result
        return result

    def _execute_module(
        self,
        module_id: str,
        action: str,
        ctx: dict[str, Any],
        learner_state: dict[str, Any] | None,
        offline_mode: bool,
        language: str,
    ) -> dict[str, Any]:
        topic = str(ctx.get("topic") or "Electric Current")

        if module_id == "tutor_misconception":
            if action == "CORRECT_MISCONCEPTION":
                detected = (learner_state or {}).get("identified_misconceptions") or detect_misconceptions(
                    student_text=ctx.get("student_text") or topic
                )
                if detected:
                    return generate_corrective_explanation(detected[0], language=language)
            return self.tutor.guide(
                question=ctx.get("question") or f"Help me understand {topic}.",
                language=language,
                student_struggling=(action == "REEXPLAIN_CONCEPT"),
                adaptation_strategy="simplify" if action == "REEXPLAIN_CONCEPT" else "smaller_steps",
                lesson_content=ctx.get("lesson_content"),
                is_online=not offline_mode,
            )

        if module_id == "retention_revision":
            return generate_active_recall_set(topic, difficulty="medium", limit=3, assessment_mode=True)

        if module_id == "exam_readiness":
            cached_exam = (learner_state or {}).get("_engine_cache", {}).get("exam")
            if cached_exam is not None and not ctx.get("include_mock_exam"):
                return cached_exam
            return self.exam_engine.evaluate(
                preferred_language=language,
                offline_mode=offline_mode,
                include_mock_exam=True,
            )

        if module_id == "virtual_lab":
            return run_simulation(str(ctx["experiment_id"]), ctx.get("params"))

        if module_id == "project_mentor":
            return self.project_engine.discover_and_recommend(
                studied_concepts=[topic],
                unavailable_resources=ctx.get("unavailable_resources"),
            )

        if module_id == "competency_assessment":
            return conduct_oral_viva_turn(
                viva_question=ctx.get("viva_question") or f"Explain {topic} in your own words.",
                expected_concepts=ctx.get("expected_concepts") or [topic],
                transcript_text=ctx.get("transcript_text") or f"{topic} is an important concept.",
                language=language,
                offline_mode=offline_mode,
            )

        if module_id == "multimodal_studio":
            return self.multimodal_studio.build_learning_package(
                lesson_id=str(ctx.get("lesson_id") or "LESSON_01"),
                title=topic,
                content=str(ctx.get("lesson_content")),
                root_concept=topic,
                language=language,
                offline_mode=offline_mode,
            )

        if module_id == "collaborative_learning":
            mgr = CollaborativeSessionManager()
            return mgr.start_sessions(
                ctx.get("student_records") or [],
                target_topic=topic,
                group_size=int(ctx.get("group_size") or 2),
                language=language,
            )

        if module_id == "socratic_debate":
            session = SocraticDebateSession(
                topic=topic,
                reference_evidence=ctx.get("reference_evidence"),
                language=language,
            )
            turn = (
                session.submit_argument(str(ctx["student_argument"]))
                if ctx.get("student_argument")
                else None
            )
            return {
                "topic": topic,
                "prompt_info": session.prompt_info,
                "turn_result": turn,
                "summary": session.build_summary() if turn else None,
            }

        if module_id == "question_paper_parser":
            return parse_question_paper(str(ctx.get("paper_text") or ""))

        raise ValueError(f"Unsupported module '{module_id}'.")
