"""Executable OpenAPI 3.1 contract loader, validator, and Flask route verifier."""

import json
from pathlib import Path
import re
import time

VALID_HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete"})
FLASK_PARAM_RE = re.compile(r"<(?:[^:>]+:)?([^>]+)>")
OPENAPI_PARAM_RE = re.compile(r"\{([^}]+)\}")

_DEFAULT_SPEC_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "round5" / "backend" / "openapi.json"
)
_SPEC_CACHE = {}


def get_default_openapi_path():
    """Return the default repository path to docs/round5/backend/openapi.json."""
    return str(_DEFAULT_SPEC_PATH)


def load_openapi_spec(spec_path=None, use_cache=True):
    """Load and cache parsed OpenAPI 3.1 JSON by resolved path and mtime."""
    target = Path(spec_path or _DEFAULT_SPEC_PATH).resolve()
    if not target.is_file():
        raise FileNotFoundError(f"OpenAPI specification not found: {target}")
    mtime_ns = target.stat().st_mtime_ns
    cache_key = str(target)
    if use_cache and cache_key in _SPEC_CACHE:
        cached_mtime, cached_spec = _SPEC_CACHE[cache_key]
        if cached_mtime == mtime_ns:
            return cached_spec
    spec = json.loads(target.read_text(encoding="utf-8"))
    if use_cache:
        _SPEC_CACHE[cache_key] = (mtime_ns, spec)
    return spec


def clear_openapi_cache():
    """Clear the cached parsed OpenAPI specifications."""
    _SPEC_CACHE.clear()


def _resolve_ref(spec, ref_str):
    if not isinstance(ref_str, str) or not ref_str.startswith("#/"):
        return None
    node = spec
    for part in ref_str[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _collect_refs(node, refs):
    if isinstance(node, dict):
        if "$ref" in node:
            refs.append(node["$ref"])
        for val in node.values():
            _collect_refs(val, refs)
    elif isinstance(node, list):
        for item in node:
            _collect_refs(item, refs)


def validate_openapi_structure(spec):
    """Validate structural integrity of an OpenAPI 3.1 document."""
    errors = []
    if not isinstance(spec, dict):
        return ["OpenAPI specification root must be a JSON object"]

    version = spec.get("openapi", "")
    if not isinstance(version, str) or not version.startswith("3.1."):
        errors.append(f"Expected OpenAPI 3.1.x, got '{version}'")

    info = spec.get("info")
    if not isinstance(info, dict) or not info.get("title") or not info.get("version"):
        errors.append("'info' must include 'title' and 'version'")

    paths = spec.get("paths")
    if not isinstance(paths, dict) or not paths:
        errors.append("'paths' must be a non-empty object")
    else:
        for path_str, path_item in paths.items():
            if not isinstance(path_str, str) or not path_str.startswith("/"):
                errors.append(f"Invalid OpenAPI path '{path_str}'")
                continue
            if not isinstance(path_item, dict):
                errors.append(f"Path item for '{path_str}' must be an object")
                continue
            for method, op in path_item.items():
                if method.lower() not in VALID_HTTP_METHODS:
                    errors.append(f"Unsupported HTTP method '{method}' on '{path_str}'")
                    continue
                if not isinstance(op, dict) or not isinstance(op.get("responses"), dict) or not op["responses"]:
                    errors.append(f"Operation '{method.upper()} {path_str}' missing non-empty 'responses'")

    refs = []
    _collect_refs(spec, refs)
    for ref in refs:
        if _resolve_ref(spec, ref) is None:
            errors.append(f"Unresolved $ref pointer: {ref}")

    return errors


def extract_flask_routes(app):
    """Return {openapi_style_path: {method, ...}} from a Flask application's url_map."""
    routes = {}
    for rule in app.url_map.iter_rules():
        if rule.endpoint == "static":
            continue
        oa_path = FLASK_PARAM_RE.sub(r"{\1}", rule.rule)
        methods = {
            m.lower() for m in rule.methods if m not in ("HEAD", "OPTIONS")
        }
        routes.setdefault(oa_path, set()).update(methods)
    return routes


def validate_flask_against_openapi(app, spec=None, spec_path=None, use_cache=True):
    """Verify registered Flask routes, HTTP methods, and path parameters against OpenAPI 3.1."""
    start = time.perf_counter()
    loaded_spec = spec if spec is not None else load_openapi_spec(spec_path, use_cache=use_cache)
    schema_errors = validate_openapi_structure(loaded_spec)

    flask_routes = extract_flask_routes(app)
    spec_paths = loaded_spec.get("paths", {}) if isinstance(loaded_spec, dict) else {}

    missing_from_spec = []
    missing_from_app = []
    path_parameter_mismatches = []
    documented_operations = 0

    for f_path, f_methods in sorted(flask_routes.items()):
        if f_path not in spec_paths:
            for m in sorted(f_methods):
                missing_from_spec.append({"path": f_path, "method": m.upper()})
            continue
        spec_methods = {
            k.lower(): v
            for k, v in spec_paths[f_path].items()
            if k.lower() in VALID_HTTP_METHODS
        }
        for m in sorted(f_methods):
            if m not in spec_methods:
                missing_from_spec.append({"path": f_path, "method": m.upper()})

    for s_path, s_item in sorted(spec_paths.items()):
        if not isinstance(s_item, dict):
            continue
        path_params = set(OPENAPI_PARAM_RE.findall(s_path))
        for m, op in sorted(s_item.items()):
            if m.lower() not in VALID_HTTP_METHODS:
                continue
            documented_operations += 1
            if s_path not in flask_routes or m.lower() not in flask_routes[s_path]:
                missing_from_app.append({"path": s_path, "method": m.upper()})

            if isinstance(op, dict):
                declared_path_params = {
                    p["name"]
                    for p in op.get("parameters", [])
                    if isinstance(p, dict) and p.get("in") == "path" and "name" in p
                }
                if path_params != declared_path_params:
                    path_parameter_mismatches.append(
                        {
                            "path": s_path,
                            "method": m.upper(),
                            "expected_path_params": sorted(path_params),
                            "declared_path_params": sorted(declared_path_params),
                        }
                    )

    duration_ms = round((time.perf_counter() - start) * 1000, 3)
    valid = (
        not schema_errors
        and not missing_from_spec
        and not missing_from_app
        and not path_parameter_mismatches
    )

    return {
        "valid": valid,
        "openapi_version": loaded_spec.get("openapi") if isinstance(loaded_spec, dict) else None,
        "spec_version": (loaded_spec.get("info") or {}).get("version") if isinstance(loaded_spec, dict) else None,
        "registered_route_count": sum(len(v) for v in flask_routes.values()),
        "documented_operation_count": documented_operations,
        "schema_errors": schema_errors,
        "missing_from_spec": missing_from_spec,
        "missing_from_app": missing_from_app,
        "path_parameter_mismatches": path_parameter_mismatches,
        "duration_ms": duration_ms,
    }
