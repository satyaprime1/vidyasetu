# AI Project Feasibility, Resource & Safety Auditor

**Package:** `ai/project_learning/`  
**Primary Entrypoints:** `audit_project_feasibility()`, `ProjectMentorEngine.start_project()`

## 1. Architecture & Components
- `resource_validator.py` (`validate_project_resources`): Checks student-declared `available_resources` and `unavailable_resources` against `required_components` and suggests technically justified low-voltage alternatives (`paperclip switch`, `2x AA battery`, `cardboard junctions`).
- `budget_validator.py` (`validate_project_budget`): Evaluates `student_budget` strictly against caller-supplied `verified_pricing` (returns `unverified_pricing` when prices are missing; never fabricates market prices).
- `difficulty_evaluator.py` (`evaluate_project_difficulty`): Uses Round 5 `ConceptGraph` to check missing prerequisites and classifies suitability into `Suitable`, `Suitable with guidance`, `Requires simplification`, or `Not suitable`.
- `project_safety_auditor.py` (`audit_project_safety`): Extends `validate_project_safety()` to flag electrical (`230V`/`mains`), chemical (`acid`, `bleach`), physical (`soldering iron`, `open flame`), and uncertain (`unknown chemical`, `unspecified voltage`) hazards. Uncertain safety is never approved (`uncertain_review_required`).
- `project_feasibility_auditor.py` (`audit_project_feasibility`): Orchestrates all checks + `suggest_project_improvements()` into the structured audit output (`feasibility_status`, `difficulty_status`, `resource_status`, `estimated_budget`, `safety_status`, `identified_issues`, `missing_components`, `improvement_suggestions`, `safe_alternatives`, `supervision_requirements`, `review_required`).

## 2. Verification & Limitations
- **Unit Tests:** All **29 AI test modules (`156` tests)** pass in `0.123s` (`tests/test_round7_feasibility_auditor.py` covers feasible, missing-resource, budget-overrun, prerequisite-gap, unsafe-rejection, and uncertain-safety cases).
- **Limitations:** Offline deterministic rules only; market prices and physical component availability must be supplied by the user/application.
