"""Feature C — Intelligent AI Module Router for VidyaSetu Round 10."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.competency_passport.passport_engine import CompetencyPassportEngine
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
    offline_capable: bool
    description: str


MODULE_CAPABILITIES: dict[str, ModuleCapability] = {
    "tutor_misconception": ModuleCapability(
        module_id="tutor_misconception",
        supported_actions=("CORRECT_MISCONCEPTION", "REEXPLAIN_CONCEPT", "STUDY_NEW_CONCEPT", "EXPLORE_ADVANCED_CONCEPT"),
        required_context=("topic",),
        offline_capable=True,
        description="Intelligent AI Tutor & Misconception Engine",
    ),
    "retention_revision": ModuleCapability(
        module_id="retention_revision",
        supported_actions=("COMPLETE_ACTIVE_RECALL", "REVISE_PREVIOUS_TOPIC", "PRACTISE_WEAK_TOPIC"),
        required_context=("topic",),
        offline_capable=True,
        description="Retention & Spaced Revision Engine",
    ),
    "exam_readiness": ModuleCapability(
        module_id="exam_readiness",
        supported_actions=("ATTEMPT_MOCK_EXAM",),
        required_context=(),
        offline_capable=True,
        description="Exam Readiness & Mock Exam Engine",
    ),
    "virtual_lab": ModuleCapability(
        module_id="virtual_lab",
        supported_actions=("COMPLETE_VIRTUAL_EXPERIMENT",),
        required_context=("experiment_id",),
        offline_capable=True,
        description="Virtual Learning Lab Simulation Engine",
    ),
    "project_mentor": ModuleCapability(
        module_id="project_mentor",
        supported_actions=("CONTINUE_PROJECT",),
        required_context=(),
        offline_capable=True,
        description="Project-Based Learning Mentor Engine",
    ),
    "competency_assessment": ModuleCapability(
        module_id="competency_assessment",
        supported_actions=("COMPLETE_ORAL_ASSESSMENT",),
        required_context=("topic",),
        offline_capable=True,
        description="Competency & Oral Assessment Engine",
    ),
    "multimodal_studio": ModuleCapability(
        module_id="multimodal_studio",
        supported_actions=("REEXPLAIN_CONCEPT", "STUDY_NEW_CONCEPT"),
        required_context=("topic", "lesson_content"),
        offline_capable=True,
        description="Adaptive Multimodal Learning Studio",
    ),
    "gemini_online_tutor": ModuleCapability(
        module_id="gemini_online_tutor",
        supported_actions=("STUDY_NEW_CONCEPT", "REEXPLAIN_CONCEPT", "EXPLORE_ADVANCED_CONCEPT"),
        required_context=("topic",),
        offline_capable=False,
        description="Online Gemini-powered Deep Explanation",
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
        self._call_cache: dict[tuple[str, str, str], dict[str, Any]] = {}

    def get_unavailable_modules(self, *, offline_mode: bool) -> list[str]:
        if not offline_mode:
            return []
        return sorted(mid for mid, cap in MODULE_CAPABILITIES.items() if not cap.offline_capable)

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
        elif action == "COMPLETE_ORAL_ASSESSMENT":
            module_id = "competency_assessment"
            why = "Direct competency demonstration needed; routed to Competency & Oral Assessment Engine."
        elif action in {"REEXPLAIN_CONCEPT", "STUDY_NEW_CONCEPT"} and pref in {"visual", "audio", "multimodal"} and ctx.get("lesson_content"):
            module_id = "multimodal_studio"
            why = f"Student prefers '{pref}' format with lesson content available; routed to Multimodal Learning Studio."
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
        """Validate availability & context, avoid duplicate calls, execute, and handle failures."""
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
        cache_key = (dedupe_key or "default", module_id, f"{action}:{topic or ''}")

        if not force_refresh and cache_key in self._call_cache:
            cached = dict(self._call_cache[cache_key])
            cached["deduplicated"] = True
            return cached

        if selection["missing_context"] and module_id == "multimodal_studio":
            # Fallback to tutor when lesson_content is absent for multimodal_studio
            selection = self.select_module(action, context=ctx, preferred_format=None, offline_mode=offline_mode)
            module_id = selection["selected_module"]

        try:
            if custom_runner is not None:
                output = custom_runner(module_id, ctx)
            else:
                output = self._execute_module(module_id, action, ctx, learner_state, offline_mode, language)
            result = {
                "ok": True,
                "action": action,
                "topic": topic,
                "selected_module": module_id,
                "why_selected": selection["why_selected"],
                "fallback_used": False,
                "deduplicated": False,
                "offline_mode": offline_mode,
                "gemini_called": False,
                "output": output,
            }
        except Exception as exc:
            # Deterministic fallback on module failure
            fallback_output = self.tutor.guide(
                question=f"Explain {topic or 'this concept'} simply.",
                language=language,
                is_online=not offline_mode,
                lesson_content=ctx.get("lesson_content"),
            )
            result = {
                "ok": True,
                "action": action,
                "topic": topic,
                "selected_module": "tutor_misconception",
                "why_selected": f"Primary module '{module_id}' failed ({type(exc).__name__}); deterministic fallback used.",
                "fallback_used": True,
                "primary_error": str(exc),
                "deduplicated": False,
                "offline_mode": offline_mode,
                "gemini_called": False,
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

        raise ValueError(f"Unsupported module '{module_id}'.")
