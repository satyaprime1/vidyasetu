"""Persistent event processing lifecycle and SHA-256 payload hashing."""

import hashlib
import json

VALID_LIFECYCLE_STATES = frozenset(
    {
        "pending",
        "processing",
        "processed",
        "duplicate",
        "retryable",
        "rejected",
        "conflict",
    }
)

ALLOWED_TRANSITIONS = {
    "pending": frozenset({"processing", "rejected", "conflict", "duplicate"}),
    "processing": frozenset({"processed", "duplicate", "retryable", "rejected", "conflict"}),
    "retryable": frozenset({"processing", "processed", "rejected", "conflict"}),
    "processed": frozenset({"duplicate", "conflict"}),
    "duplicate": frozenset({"duplicate"}),
    "rejected": frozenset({"rejected"}),
    "conflict": frozenset({"conflict"}),
}


def compute_event_payload_hash(entity_type, entity_id, payload):
    """Compute a deterministic SHA-256 hex digest for event identity comparison."""
    canonical = {
        "entity_type": entity_type,
        "entity_id": str(entity_id),
        "payload": payload if isinstance(payload, dict) else {},
    }
    serialized = json.dumps(
        canonical, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def can_transition(from_state, to_state):
    """Return True if transitioning from from_state to to_state is valid."""
    if from_state not in VALID_LIFECYCLE_STATES or to_state not in VALID_LIFECYCLE_STATES:
        return False
    return to_state in ALLOWED_TRANSITIONS.get(from_state, frozenset())


def validate_transition(from_state, to_state):
    """Raise ValueError on an illegal event lifecycle state transition."""
    if not can_transition(from_state, to_state):
        raise ValueError(
            f"Illegal event lifecycle transition: {from_state} -> {to_state}"
        )


def build_event_result(
    event_id,
    lifecycle_state,
    newly_processed=False,
    already_processed=False,
    retryable=False,
    attempts=1,
    rejection_reason=None,
    conflict_reason=None,
):
    """Construct a consistent per-event synchronization acknowledgement object."""
    return {
        "event_id": event_id,
        "lifecycle_state": lifecycle_state,
        "newly_processed": newly_processed,
        "already_processed": already_processed,
        "retryable": retryable,
        "attempts": attempts,
        "rejection_reason": rejection_reason,
        "conflict_reason": conflict_reason,
    }


def recover_stuck_processing_events(conn, max_retries=3):
    """Recover any events left in 'processing' after an interrupted request."""
    rows = conn.execute(
        "SELECT event_id, processing_attempts FROM activity_events "
        "WHERE lifecycle_state = 'processing';"
    ).fetchall()
    recovered = 0
    for row in rows:
        next_state = "retryable" if row["processing_attempts"] < max_retries else "rejected"
        err_code = "INTERRUPTED_REQUEST" if next_state == "retryable" else "MAX_RETRIES_EXCEEDED"
        conn.execute(
            """
            UPDATE activity_events
            SET lifecycle_state = ?,
                last_error_code = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE event_id = ? AND lifecycle_state = 'processing';
            """,
            (next_state, err_code, row["event_id"]),
        )
        recovered += 1
    return recovered
