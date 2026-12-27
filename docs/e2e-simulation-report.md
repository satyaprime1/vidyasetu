# VidyaSetu – End-to-End Student Journey Simulation Report

- **Generated (UTC):** `2026-12-27T05:39:44Z`
- **Overall Result:** `PASS`
- **Dataset:** `sample_data/lessons.json` + `sample_data/quizzes.json` (illustrative simulation, not live Flask/React traffic)

## 1. Online Vault Seed
- **Lessons Cached:** `10` (`5` English + `5` Telugu)
- **Quiz Bank Items Cached:** `24`
- **Total Core Footprint:** `158,555` bytes (`154.84 KB`)

## 2. Offline-to-Online Sync Summary (`10` Queued Events)
| Category | Count | Details |
| :--- | ---: | :--- |
| Accepted | 7 | `sim-evt-001`, `sim-evt-003`, `sim-evt-002`, `sim-evt-004`, `sim-quiz-001`, `sim-quiz-002`, `sim-quiz-003` |
| Deduplicated | 2 | `sim-evt-002`, `sim-quiz-002` |
| Conflicts Resolved | 1 | Monotonic status precedence preserved `completed` |
| Malformed Rejected | 1 | Missing or empty 'event_id'. |

## 3. Learning Insights
- **Completed Lessons:** `4 / 10` (`40.00%`)
- **In-Progress Lessons:** `1`
- **Weak Topics Needing Revision (`< 70%`):** `Linear Equations`, `Photosynthesis and Plant Nutrition (Advanced)`
- **Telugu Unicode Preserved End-to-End:** `YES`

| Topic | Quiz Accuracy | Status |
| :--- | ---: | :--- |
| Linear Equations | 33.33% | Needs Revision |
| Photosynthesis and Plant Nutrition (Advanced) | 66.67% | Needs Revision |
| నీటి సంరక్షణ (Water Conservation) | 100.00% | On Track |

## 4. Invariant Verification
| Invariant | Result |
| :--- | :--- |
| `vaultLoaded` | PASS |
| `duplicatesSuppressed` | PASS |
| `conflictsResolvedDeterministically` | PASS |
| `malformedRejectedSafely` | PASS |
| `completionPercentClamped` | PASS |
| `teluguUnicodePreserved` | PASS |
| `weakTopicsFlagged` | PASS |
