# Student Skill Passport (`competency_passport_service.py`)

- Tables: `skill_passports`, `skill_passport_entries`, `skill_passport_history`.
- Separates `claim_type` (`backend_evidence`, `authorised_competency_assessment`, `ai_inferred_competency`, `verified_achievement`) from `verification_status` (`unverified`, `pending_verification`, `verified`, `revoked`).
- Enforces that `ai_inferred_competency` and `verified` claims cannot be marked `verified` by students (`403 Forbidden`); only admins or `X-Internal-Service-Key` verifiers can issue `verified` status.
- Records append-only `skill_passport_history` on every creation or entry update.
