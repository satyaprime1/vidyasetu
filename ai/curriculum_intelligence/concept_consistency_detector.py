"""Feature 2A — Cross-Resource Concept Consistency Detector."""

from __future__ import annotations

import re
from typing import Any

from ai.curriculum_intelligence.content_consistency_auditor import _CONTRADICTION_PAIRS
from ai.quality_engine.multilingual_quality import CURATED_TELUGU_SCIENCE_TERMS, evaluate_telugu_english_quality
from ai.trust_engine.claim_checker import detect_unsupported_claims
from ai.trust_engine.evidence_verifier import verify_evidence_grounding

SUPPORTED_RESOURCE_TYPES: tuple[str, ...] = (
    "textbook_chapter",
    "learning_notes",
    "telugu_explanation",
    "english_explanation",
    "concept_diagram",
    "audio_script",
    "assessment_question",
    "project_guide",
    "virtual_experiment",
    "previous_curriculum",
)

# Canonical unit expectations for common physical quantities
_CANONICAL_UNITS: dict[str, tuple[str, set[str]]] = {
    "electric current": ("A (ampere)", {"a", "ampere", "amperes", "ma", "milliampere"}),
    "voltage": ("V (volt)", {"v", "volt", "volts", "kv", "mv"}),
    "resistance": ("ohm (Ω)", {"ohm", "ohms", "ω", "kohm"}),
    "power": ("W (watt)", {"w", "watt", "watts", "kw", "mw"}),
    "force": ("N (newton)", {"n", "newton", "newtons"}),
    "pressure": ("Pa (N/m^2)", {"pa", "pascal", "n/m^2", "n/m2"}),
}

_UNIT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("electric current", re.compile(r"\b(?:current|i)\s*(?:is|=|in|measured in)\s*[^.\n]*?\b(amperes?|amps?|ma|milliamperes?|volts?|ohms?|watts?)\b", re.I)),
    ("voltage", re.compile(r"\b(?:voltage|potential difference|v)\s*(?:is|=|in|measured in)\s*[^.\n]*?\b(volts?|kv|mv|amperes?|ohms?|watts?)\b", re.I)),
    ("resistance", re.compile(r"\b(?:resistance|r)\s*(?:is|=|in|measured in)\s*[^.\n]*?\b(ohms?|kohm|ω|volts?|amperes?)\b", re.I)),
    ("power", re.compile(r"\b(?:power|p)\s*(?:is|=|in|measured in)\s*[^.\n]*?\b(watts?|kw|mw|joules?|volts?|amperes?)\b", re.I)),
    ("force", re.compile(r"\b(?:force|f)\s*(?:is|=|in|measured in)\s*[^.\n]*?\b(newtons?|n|kg|joules?|pascals?)\b", re.I)),
    ("pressure", re.compile(r"\b(?:pressure)\s*(?:is|=|in|measured in)\s*[^.\n]*?\b(pascals?|pa|n/m\^2|n/m2|newtons?|kg)\b", re.I)),
]

_FORMULA_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_]*)\s*=\s*([A-Za-z0-9_]+(?:\s*[*/×÷+-]\s*[A-Za-z0-9_]+)+)")
_NUMERIC_RESULT_RE = re.compile(r"\b([A-Za-z])\s*=\s*(-?\d+(?:\.\d+)?)\s*(A|V|W|N|Pa|ohm|Ω|ampere|volt|watt)?\b", re.I)

_EXTENDED_CONTRADICTIONS: tuple[tuple[str, str, str], ...] = _CONTRADICTION_PAIRS + (
    ("current is the flow of protons", "current is the flow of electric charge", "Contradiction on charge carriers in electric current."),
    ("resistance increases current", "resistance opposes current", "Contradiction on effect of resistance on electric current."),
    ("open circuit allows current", "closed circuit is required for current", "Contradiction on open vs closed circuit."),
)


def _normalize_formula(expr: str) -> str:
    return re.sub(r"\s+", "", expr.replace("×", "*").replace("÷", "/")).upper()


def _extract_formulas(text: str) -> list[str]:
    return [_normalize_formula(f"{m.group(1)}={m.group(2)}") for m in _FORMULA_RE.finditer(text or "")]


def _extract_units(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for qty, pat in _UNIT_PATTERNS:
        m = pat.search(text or "")
        if m:
            found[qty] = m.group(1).lower()
    return found


def _normalize_unit_token(unit: str) -> str:
    u = unit.strip().lower()
    if u in {"amp", "amps", "ampere", "amperes"}:
        return "a"
    if u in {"milliampere", "milliamperes"}:
        return "ma"
    if u in {"volt", "volts"}:
        return "v"
    if u in {"ohm", "ohms", "ω"}:
        return "ohm"
    if u in {"watt", "watts"}:
        return "w"
    if u in {"newton", "newtons"}:
        return "n"
    if u in {"pascal", "pascals", "n/m2", "n/m^2"}:
        return "pa"
    return u


def _extract_example_assignments(examples: list[str], content: str) -> dict[str, set[str]]:
    """Extract numeric variable assignments (e.g., I=2A) from explicit examples."""
    assignments: dict[str, set[str]] = {}
    for text in examples:
        for m in _NUMERIC_RESULT_RE.finditer(text or ""):
            var = m.group(1).upper()
            val = m.group(2)
            unit = _normalize_unit_token(m.group(3) or "")
            assignments.setdefault(var, set()).add(f"{val}{unit}")
    if not examples and "example" in (content or "").lower():
        for m in _NUMERIC_RESULT_RE.finditer(content):
            var = m.group(1).upper()
            val = m.group(2)
            unit = _normalize_unit_token(m.group(3) or "")
            assignments.setdefault(var, set()).add(f"{val}{unit}")
    return assignments


def detect_concept_consistency(
    *,
    resources: list[dict[str, Any]],
) -> dict[str, Any]:
    """Detect cross-resource inconsistencies using authoritative sources (never majority vote)."""
    by_concept: dict[str, list[dict[str, Any]]] = {}
    for idx, res in enumerate(resources):
        if not isinstance(res, dict):
            continue
        cid = str(res.get("concept_id") or res.get("topic") or "general").strip()
        entry = {
            "resource_id": str(res.get("resource_id") or f"res_{idx + 1}"),
            "resource_type": str(res.get("resource_type") or "learning_notes"),
            "content": str(res.get("content") or ""),
            "formula": str(res.get("formula") or ""),
            "units": res.get("units") or {},
            "outcome_description": str(res.get("outcome_description") or ""),
            "source_ref": str(res.get("source_ref") or f"ref_{idx + 1}"),
            "is_authoritative": bool(res.get("is_authoritative") or res.get("is_official")),
            "version": str(res.get("version") or "current"),
            "key_terms": res.get("key_terms") or [],
            "examples": [str(e) for e in (res.get("examples") or []) if e],
        }
        by_concept.setdefault(cid, []).append(entry)

    issues: list[dict[str, Any]] = []

    def _add_issue(
        *,
        concept_id: str,
        affected: list[str],
        statements: list[dict[str, str]],
        source_refs: list[str],
        issue_type: str,
        severity: str,
        confidence: float,
        uncertainty_reason: str | None,
        suggestion: str,
        authority_status: str,
    ) -> None:
        issues.append(
            {
                "concept_id": concept_id,
                "affected_resources": affected,
                "conflicting_statements": statements,
                "source_references": sorted(set(source_refs)),
                "inconsistency_type": issue_type,
                "severity": severity,
                "confidence": round(confidence, 2),
                "uncertainty_reason": uncertainty_reason,
                "suggested_correction": suggestion,
                "authority_status": authority_status,
                "human_review_required": True,
                "auto_overwritten": False,
            }
        )

    for cid, group in by_concept.items():
        auth_sources = [r for r in group if r["is_authoritative"]]
        auth = auth_sources[0] if auth_sources else None
        authority_status = "authoritative_source_verified" if auth else "unresolved_no_authoritative_source"
        base_conf = 0.90 if auth else 0.58
        base_uncert = None if auth else "No approved authoritative source supplied; majority vote is not used."

        # 1. Formula consistency (compare against authoritative formula if present, else pairwise)
        formula_map: dict[str, list[dict[str, Any]]] = {}
        for r in group:
            f_list = [_normalize_formula(r["formula"])] if r["formula"] else []
            f_list.extend(_extract_formulas(r["content"]))
            for f in set(f_list):
                if f:
                    formula_map.setdefault(f, []).append(r)

        if len(formula_map) > 1:
            if auth:
                auth_formulas = set([_normalize_formula(auth["formula"])] if auth["formula"] else []) | set(_extract_formulas(auth["content"]))
                auth_formulas.discard("")
                for f_str, r_list in formula_map.items():
                    if auth_formulas and f_str not in auth_formulas:
                        for bad_r in r_list:
                            _add_issue(
                                concept_id=cid,
                                affected=[auth["resource_id"], bad_r["resource_id"]],
                                statements=[
                                    {"resource_id": auth["resource_id"], "statement": f"Authoritative formula: {', '.join(sorted(auth_formulas))}"},
                                    {"resource_id": bad_r["resource_id"], "statement": f"Conflicting formula: {f_str}"},
                                ],
                                source_refs=[auth["source_ref"], bad_r["source_ref"]],
                                issue_type="incorrect_formula",
                                severity="high",
                                confidence=0.94,
                                uncertainty_reason=None,
                                suggestion=f"Update '{bad_r['resource_id']}' formula to match authoritative source '{auth['source_ref']}'.",
                                authority_status=authority_status,
                            )
            else:
                all_r = [r for rlist in formula_map.values() for r in rlist]
                _add_issue(
                    concept_id=cid,
                    affected=[r["resource_id"] for r in all_r],
                    statements=[{"resource_id": r["resource_id"], "statement": f} for f, rlist in formula_map.items() for r in rlist],
                    source_refs=[r["source_ref"] for r in all_r],
                    issue_type="conflicting_formulas",
                    severity="high",
                    confidence=0.60,
                    uncertainty_reason=base_uncert,
                    suggestion="Verify conflicting formulas against an approved curriculum textbook before updating.",
                    authority_status=authority_status,
                )

        # 2. Unit consistency
        unit_obs: dict[str, list[tuple[dict[str, Any], str]]] = {}
        for r in group:
            extracted = _extract_units(r["content"])
            if isinstance(r["units"], dict):
                for k, v in r["units"].items():
                    extracted[str(k).lower()] = str(v)
            for qty, uval in extracted.items():
                unit_obs.setdefault(qty, []).append((r, _normalize_unit_token(uval)))

        for qty, obs_list in unit_obs.items():
            distinct_units = {u for _, u in obs_list}
            if len(distinct_units) > 1:
                auth_u = next((u for r, u in obs_list if r["is_authoritative"]), None)
                affected_r = [r["resource_id"] for r, _ in obs_list]
                _add_issue(
                    concept_id=cid,
                    affected=affected_r,
                    statements=[{"resource_id": r["resource_id"], "statement": f"{qty} unit='{u}'"} for r, u in obs_list],
                    source_refs=[r["source_ref"] for r, _ in obs_list],
                    issue_type="inconsistent_units",
                    severity="high",
                    confidence=0.92 if auth_u else 0.62,
                    uncertainty_reason=None if auth_u else base_uncert,
                    suggestion=f"Standardise '{qty}' unit to '{auth_u or _CANONICAL_UNITS.get(qty, ('SI unit', set()))[0]}'.",
                    authority_status=authority_status,
                )

        # 3. Contradictory definitions & scientific claims (using Trust Engine + Contradiction Pairs)
        if auth and auth["content"].strip():
            auth_sources_payload = [{"lesson_id": auth["resource_id"], "section_id": auth["source_ref"], "content": auth["content"]}]
            for r in group:
                if r["resource_id"] == auth["resource_id"]:
                    continue
                if r["resource_type"] == "telugu_explanation":
                    te_eval = evaluate_telugu_english_quality(
                        r["content"],
                        expected_language="te",
                        expected_terms=[CURATED_TELUGU_SCIENCE_TERMS[t.lower()] for t in (r["key_terms"] or auth["key_terms"]) if t.lower() in CURATED_TELUGU_SCIENCE_TERMS] or None,
                    )
                    if not te_eval["passed"]:
                        _add_issue(
                            concept_id=cid,
                            affected=[auth["resource_id"], r["resource_id"]],
                            statements=[
                                {"resource_id": auth["resource_id"], "statement": auth["content"][:160]},
                                {"resource_id": r["resource_id"], "statement": f"Telugu terminology/quality issues: {te_eval['issues']}"},
                            ],
                            source_refs=[auth["source_ref"], r["source_ref"]],
                            issue_type="different_technical_terminology",
                            severity="medium",
                            confidence=0.86,
                            uncertainty_reason=None,
                            suggestion="Align Telugu scientific terminology with curated VidyaSetu Telugu-English glossary.",
                            authority_status=authority_status,
                        )
                    continue

                ev = verify_evidence_grounding(r["content"], auth_sources_payload)
                claims = detect_unsupported_claims(r["content"], [auth["content"]])
                combined = f"{auth['content']} {r['content']}".lower()
                explicit_contra = [msg for w, _right, msg in _EXTENDED_CONTRADICTIONS if w in combined]

                if explicit_contra or (ev["grounding_status"] != "lesson_grounded" and claims["has_unsupported_claims"]):
                    itype = "contradictory_definitions" if explicit_contra else (
                        "outdated_information" if r["resource_type"] == "previous_curriculum" else "contradictory_or_ungrounded_statement"
                    )
                    _add_issue(
                        concept_id=cid,
                        affected=[auth["resource_id"], r["resource_id"]],
                        statements=[
                            {"resource_id": auth["resource_id"], "statement": auth["content"][:180]},
                            {"resource_id": r["resource_id"], "statement": r["content"][:180]},
                        ],
                        source_refs=[auth["source_ref"], r["source_ref"]],
                        issue_type=itype,
                        severity="high" if explicit_contra else "medium",
                        confidence=0.91 if explicit_contra else 0.78,
                        uncertainty_reason=None if explicit_contra else "Diverges from authoritative source grounding; verify intent (e.g., simplification vs contradiction).",
                        suggestion=f"Align '{r['resource_id']}' with authoritative source '{auth['source_ref']}'.",
                        authority_status=authority_status,
                    )
        else:
            # No authoritative source: check explicit contradiction pairs across resources
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    r1, r2 = group[i], group[j]
                    blob = f"{r1['content']} {r2['content']}".lower()
                    for w, _right, msg in _EXTENDED_CONTRADICTIONS:
                        if w in blob:
                            _add_issue(
                                concept_id=cid,
                                affected=[r1["resource_id"], r2["resource_id"]],
                                statements=[
                                    {"resource_id": r1["resource_id"], "statement": r1["content"][:160]},
                                    {"resource_id": r2["resource_id"], "statement": r2["content"][:160]},
                                ],
                                source_refs=[r1["source_ref"], r2["source_ref"]],
                                issue_type="contradictory_definitions",
                                severity="high",
                                confidence=base_conf,
                                uncertainty_reason=base_uncert,
                                suggestion=f"Resolve contradiction ({msg}) using an approved textbook reference.",
                                authority_status=authority_status,
                            )

        # 4. Inconsistent learning outcome descriptions
        outcome_descs = [(r, r["outcome_description"].strip()) for r in group if r["outcome_description"].strip()]
        if len({d.lower() for _, d in outcome_descs}) > 1:
            _add_issue(
                concept_id=cid,
                affected=[r["resource_id"] for r, _ in outcome_descs],
                statements=[{"resource_id": r["resource_id"], "statement": d} for r, d in outcome_descs],
                source_refs=[r["source_ref"] for r, _ in outcome_descs],
                issue_type="inconsistent_learning_outcome_description",
                severity="medium",
                confidence=0.85 if auth else 0.65,
                uncertainty_reason=None if auth else base_uncert,
                suggestion="Standardise learning outcome phrasing to match the approved curriculum document.",
                authority_status=authority_status,
            )

        # 5. Conflicting worked examples (matching input variables but different computed output)
        ex_obs = [(r, _extract_example_assignments(r["examples"], r["content"])) for r in group]
        ex_with_vals = [(r, vals) for r, vals in ex_obs if len(vals) >= 2]
        if len(ex_with_vals) >= 2:
            # Compare if two resources share at least 2 identical input assignments but differ on another variable
            for i in range(len(ex_with_vals)):
                for j in range(i + 1, len(ex_with_vals)):
                    r1, v1 = ex_with_vals[i]
                    r2, v2 = ex_with_vals[j]
                    shared_vars = set(v1) & set(v2)
                    identical = [v for v in shared_vars if v1[v] == v2[v]]
                    divergent = [v for v in shared_vars if v1[v] != v2[v]]
                    if len(identical) >= 2 and divergent:
                        _add_issue(
                            concept_id=cid,
                            affected=[r1["resource_id"], r2["resource_id"]],
                            statements=[
                                {"resource_id": r1["resource_id"], "statement": f"Example values: { {k: sorted(val) for k, val in v1.items()} }"},
                                {"resource_id": r2["resource_id"], "statement": f"Example values: { {k: sorted(val) for k, val in v2.items()} }"},
                            ],
                            source_refs=[r1["source_ref"], r2["source_ref"]],
                            issue_type="conflicting_examples",
                            severity="high",
                            confidence=0.89 if (r1["is_authoritative"] or r2["is_authoritative"]) else 0.68,
                            uncertainty_reason=None if (r1["is_authoritative"] or r2["is_authoritative"]) else base_uncert,
                            suggestion=f"Verify worked example calculation for {', '.join(sorted(divergent))} against the authoritative formula.",
                            authority_status=authority_status,
                        )

    return {
        "ok": True,
        "concepts_checked": len(by_concept),
        "issues_detected": len(issues),
        "consistent": len(issues) == 0,
        "issues": issues,
        "majority_vote_used": False,
        "auto_overwritten": False,
    }
