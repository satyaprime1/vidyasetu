# Round 9 Security Review

- Integration routes require `@require_admin_or_internal_service()` (`403` for students).
- Retention policy and governance audit routes require `@require_auth(roles={"admin"})`.
- Student governance dry-run preview enforces `resolve_authorized_student_id` (`403` cross-student access) and logs every preview to `data_governance_audit`.
