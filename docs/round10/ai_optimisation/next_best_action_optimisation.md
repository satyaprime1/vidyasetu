# Next-Best-Action Optimisation

Implemented in `ai/orchestrator/action_engine.py`:

- **Supported Actions:** `STUDY_NEW_CONCEPT`, `REEXPLAIN_CONCEPT`, `CORRECT_MISCONCEPTION`, `PRACTISE_WEAK_TOPIC`, `COMPLETE_ACTIVE_RECALL`, `REVISE_PREVIOUS_TOPIC`, `ATTEMPT_MOCK_EXAM`, `COMPLETE_VIRTUAL_EXPERIMENT`, `CONTINUE_PROJECT`, `COMPLETE_ORAL_ASSESSMENT`, `DEVELOP_COMPETENCY`, `EXPLORE_ADVANCED_CONCEPT`, plus `INSUFFICIENT_EVIDENCE` when `require_evidence_when_empty=True` and no history/goals exist.
- **Configurable Policy:** `DecisionPolicy` dataclass controls base scores, goal alignment bonus, outdated evidence penalty, ineffective outcome penalty, mastery/weak thresholds, and deterministic `tie_break_order`.
- **Prerequisite Gate:** Blocks `STUDY_NEW_CONCEPT` and `EXPLORE_ADVANCED_CONCEPT` when `ConceptGraph.find_missing_prerequisites` finds unmet prerequisites.
- **Anti-Repeat & Outcome Feedback:** Deprioritizes immediate prior actions (`recent_actions`) and penalizes actions classified as `NOT_EFFECTIVE` in prior intervention outcomes.
