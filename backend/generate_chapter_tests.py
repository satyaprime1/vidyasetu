"""Pre-generate solved 20-question chapter tests (10 Easy, 5 Medium, 5 Hard) with free-tier rate pacing."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
for p in (str(BACKEND_DIR), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from services.chapter_test_service import (  # noqa: E402
    cache_key,
    generate_chapter_test_with_gemini,
    load_tests_cache,
    save_tests_cache,
)

CATALOG_PATH = BACKEND_DIR / "data" / "textbooks" / "catalog.json"
FRONTEND_OFFLINE_OUT = REPO_ROOT / "src" / "data" / "offlineChapterTests.json"


def _export_frontend_bundle(tests_map: dict) -> None:
    FRONTEND_OFFLINE_OUT.parent.mkdir(parents=True, exist_ok=True)
    FRONTEND_OFFLINE_OUT.write_text(
        json.dumps(tests_map, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Exported offline fallback bundle -> {FRONTEND_OFFLINE_OUT} ({len(tests_map)} tests)", flush=True)


def main(language: str = "en", delay_seconds: float = 5.5, book_filter: str | None = None) -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    cache = load_tests_cache()
    tests_map = cache.setdefault("tests", {})

    tasks = []
    for book in catalog.get("books", []):
        if book_filter and book.get("id") != book_filter:
            continue
        for chapter in book.get("chapters", []):
            key = cache_key(book["id"], chapter["id"], language)
            if key not in tests_map:
                tasks.append((book, chapter, key))

    scope = f"{language} / book={book_filter}" if book_filter else language
    print(f"Already cached: {len(tests_map)} | To generate ({scope}): {len(tasks)}", flush=True)
    if not tasks:
        _export_frontend_bundle(tests_map)
        return

    t_start = time.perf_counter()
    done = 0
    failed = 0

    for idx, (book, chapter, key) in enumerate(tasks, start=1):
        for attempt in range(3):
            try:
                payload = generate_chapter_test_with_gemini(
                    book, chapter, language=language, timeout_seconds=45.0
                )
                tests_map[key] = payload
                save_tests_cache(cache)
                _export_frontend_bundle(tests_map)
                done += 1
                print(f"[{idx}/{len(tasks)}] OK {key} ({payload['counts']})", flush=True)
                break
            except Exception as exc:
                msg = str(exc)
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                    wait_s = 55
                    print(f"[{idx}/{len(tasks)}] RATE LIMIT {key} — waiting {wait_s}s...", flush=True)
                    time.sleep(wait_s)
                    continue
                if attempt < 2 and ("503" in msg or "UNAVAILABLE" in msg or "Expecting" in msg):
                    wait_s = 10 * (attempt + 1)
                    print(f"[{idx}/{len(tasks)}] RETRY {key} in {wait_s}s ({msg[:80]})", flush=True)
                    time.sleep(wait_s)
                    continue
                failed += 1
                print(f"[{idx}/{len(tasks)}] FAIL {key}: {msg[:140]}", flush=True)
                break
        if idx < len(tasks):
            time.sleep(delay_seconds)

    _export_frontend_bundle(tests_map)
    print(
        f"Finished in {time.perf_counter() - t_start:.1f}s | generated={done} | failed={failed} | total_cached={len(tests_map)}",
        flush=True,
    )


if __name__ == "__main__":
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    only_book = sys.argv[2] if len(sys.argv) > 2 else None
    main(language=lang, book_filter=only_book)
