# Round 11 Backend Architecture

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`

## Architecture Summary

Round 11 extends VidyaSetu with three modular backend layers:
1. **Unified Learning Evidence Layer (`backend/services/unified_evidence_service.py`):** Reuses `learner_evidence_service.py` (7 Round 7 sources) and adds adapters for `assessment_attempts`, `multimodal_activities`, `learning_journey_activities`, `peer_teaching_sessions`, `socratic_discussion_messages`, and `competency_evidence` (13 total sources).
2. **Competency Intelligence, Skill Passport & AI Data Contracts (`backend/services/competency_passport_service.py`):** Manages provenance-tracked `competency_evidence`, versioned `skill_passports` / `skill_passport_entries` / `skill_passport_history`, `/curriculum-evidence`, and `/learning-patterns/evidence`.
3. **Collaborative Learning, Peer Teaching & Socratic Discussion (`backend/services/collaboration_service.py`):** Manages `learning_groups`, `learning_group_members`, `learning_group_history`, `peer_teaching_sessions`, `socratic_discussions`, `socratic_discussion_participants`, and `socratic_discussion_messages`.
