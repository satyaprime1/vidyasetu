"""OpenAPI contract compatibility guard and semantic breaking-change detector."""

from services.api_contract_service import VALID_HTTP_METHODS, _resolve_ref


def _deref_schema(spec, schema):
    if not isinstance(schema, dict):
        return {}
    if "$ref" in schema:
        target = _resolve_ref(spec, schema["$ref"])
        return target if isinstance(target, dict) else {}
    return schema


def _extract_json_schema(spec, container):
    if not isinstance(container, dict):
        return {}
    content = container.get("content", {})
    app_json = content.get("application/json", {})
    return _deref_schema(spec, app_json.get("schema", {}))


def _param_map(op):
    out = {}
    for p in op.get("parameters", []):
        if isinstance(p, dict) and "name" in p and "in" in p:
            out[(p["in"], p["name"])] = p
    return out


def _security_set(op):
    sec = op.get("security") or []
    names = set()
    for item in sec:
        if isinstance(item, dict):
            names.update(item.keys())
    return frozenset(names)


def compare_openapi_contracts(baseline_spec, current_spec):
    """Compare baseline and current OpenAPI 3.1 contracts, ignoring cosmetic edits."""
    breaking = []
    non_breaking = []

    base_paths = baseline_spec.get("paths", {})
    curr_paths = current_spec.get("paths", {})

    for path, base_item in sorted(base_paths.items()):
        if path not in curr_paths:
            breaking.append({"type": "removed_endpoint", "path": path})
            continue
        curr_item = curr_paths[path]
        for method, base_op in sorted(base_item.items()):
            if method.lower() not in VALID_HTTP_METHODS:
                continue
            if method not in curr_item:
                breaking.append(
                    {"type": "removed_method", "path": path, "method": method.upper()}
                )
                continue

            curr_op = curr_item[method]
            m_upper = method.upper()

            # 1. Security requirement changes
            base_sec = _security_set(base_op)
            curr_sec = _security_set(curr_op)
            if base_sec != curr_sec:
                breaking.append(
                    {
                        "type": "security_changed",
                        "path": path,
                        "method": m_upper,
                        "baseline": sorted(base_sec),
                        "current": sorted(curr_sec),
                    }
                )

            # 2. Parameters
            base_params = _param_map(base_op)
            curr_params = _param_map(curr_op)
            for key, bp in base_params.items():
                if key not in curr_params:
                    if bp.get("required"):
                        breaking.append({"type": "removed_required_parameter", "path": path, "method": m_upper, "parameter": key[1]})
                    else:
                        non_breaking.append({"type": "removed_optional_parameter", "path": path, "method": m_upper, "parameter": key[1]})
                    continue
                cp = curr_params[key]
                b_type = (bp.get("schema") or {}).get("type")
                c_type = (cp.get("schema") or {}).get("type")
                if b_type != c_type:
                    breaking.append({"type": "parameter_type_changed", "path": path, "method": m_upper, "parameter": key[1], "from": b_type, "to": c_type})
                if not bp.get("required") and cp.get("required"):
                    breaking.append({"type": "parameter_became_required", "path": path, "method": m_upper, "parameter": key[1]})
            for key, cp in curr_params.items():
                if key not in base_params:
                    if cp.get("required"):
                        breaking.append({"type": "added_required_parameter", "path": path, "method": m_upper, "parameter": key[1]})
                    else:
                        non_breaking.append({"type": "added_optional_parameter", "path": path, "method": m_upper, "parameter": key[1]})

            # 3. Request body schema
            base_req = _extract_json_schema(baseline_spec, base_op.get("requestBody"))
            curr_req = _extract_json_schema(current_spec, curr_op.get("requestBody"))
            base_req_required = set(base_req.get("required", []))
            curr_req_required = set(curr_req.get("required", []))
            for added_req in sorted(curr_req_required - base_req_required):
                breaking.append({"type": "added_required_request_field", "path": path, "method": m_upper, "field": added_req})
            base_req_props = base_req.get("properties", {})
            curr_req_props = curr_req.get("properties", {})
            for fname, fschema in base_req_props.items():
                if fname not in curr_req_props:
                    breaking.append({"type": "removed_request_field", "path": path, "method": m_upper, "field": fname})
                elif fschema.get("type") != curr_req_props[fname].get("type"):
                    breaking.append({"type": "request_field_type_changed", "path": path, "method": m_upper, "field": fname})
            for fname in sorted(set(curr_req_props) - set(base_req_props)):
                if fname not in curr_req_required:
                    non_breaking.append({"type": "added_optional_request_field", "path": path, "method": m_upper, "field": fname})

            # 4. Responses (status codes + required fields)
            base_resps = base_op.get("responses", {})
            curr_resps = curr_op.get("responses", {})
            for code, b_resp in base_resps.items():
                if code not in curr_resps:
                    breaking.append({"type": "removed_response_status", "path": path, "method": m_upper, "status_code": code})
                    continue
                b_schema = _extract_json_schema(baseline_spec, b_resp)
                c_schema = _extract_json_schema(current_spec, curr_resps[code])
                b_props = b_schema.get("properties", {})
                c_props = c_schema.get("properties", {})
                for rfield in b_props:
                    if rfield not in c_props:
                        breaking.append({"type": "removed_response_field", "path": path, "method": m_upper, "status_code": code, "field": rfield})
                for rfield in sorted(set(c_props) - set(b_props)):
                    non_breaking.append({"type": "added_response_field", "path": path, "method": m_upper, "status_code": code, "field": rfield})
            for code in sorted(set(curr_resps) - set(base_resps)):
                non_breaking.append({"type": "added_response_status", "path": path, "method": m_upper, "status_code": code})

    for path, curr_item in sorted(curr_paths.items()):
        if path not in base_paths:
            non_breaking.append({"type": "added_endpoint", "path": path})
            continue
        for method in sorted(curr_item):
            if method.lower() in VALID_HTTP_METHODS and method not in base_paths[path]:
                non_breaking.append({"type": "added_method", "path": path, "method": method.upper()})

    recommended_bump = (
        "major" if breaking else ("minor" if non_breaking else "patch")
    )
    return {
        "compatible": len(breaking) == 0,
        "recommended_bump": recommended_bump,
        "breaking_changes": breaking,
        "non_breaking_changes": non_breaking,
        "summary": {
            "breaking_count": len(breaking),
            "non_breaking_count": len(non_breaking),
        },
    }
