import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from config import Config
from services.api_compatibility import compare_openapi_contracts
from services.api_contract_service import (
    clear_openapi_cache,
    load_openapi_spec,
    validate_flask_against_openapi,
)


def run_benchmark():
    with tempfile.TemporaryDirectory() as td:
        class Cfg(Config):
            DATABASE_PATH = os.path.join(td, "bench_contracts.db")
            TESTING = True

        app = create_app(Cfg)
        clear_openapi_cache()

        t0 = time.perf_counter()
        cold_report = validate_flask_against_openapi(app, use_cache=True)
        cold_ms = round((time.perf_counter() - t0) * 1000, 3)

        t1 = time.perf_counter()
        for _ in range(50):
            validate_flask_against_openapi(app, use_cache=True)
        warm_avg_ms = round(((time.perf_counter() - t1) * 1000) / 50, 3)

        spec = load_openapi_spec(use_cache=True)
        t2 = time.perf_counter()
        for _ in range(50):
            compare_openapi_contracts(spec, spec)
        compat_avg_ms = round(((time.perf_counter() - t2) * 1000) / 50, 3)

        print(
            {
                "valid": cold_report["valid"],
                "operations": cold_report["documented_operation_count"],
                "cold_validation_ms": cold_ms,
                "warm_cached_validation_avg_ms": warm_avg_ms,
                "compatibility_check_avg_ms": compat_avg_ms,
            }
        )


if __name__ == "__main__":
    run_benchmark()
