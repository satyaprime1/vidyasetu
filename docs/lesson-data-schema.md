# VidyaSetu – Lesson Data Schema Specification

This document defines the JSON schema used by `sample_data/lessons.json` and expected by the planned VidyaSetu IndexedDB vault and Flask/SQLite backend.

---

## 1. Top-Level Bundle Schema

`sample_data/lessons.json` uses a self-describing root object so offline clients can verify schema compatibility and content disclaimers without external network calls.

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `schemaVersion` | `string` | Yes | Semantic version of the lesson schema (currently `"1.0.0"`). |
| `dataset` | `string` | Yes | Human-readable name of the lesson dataset. |
| `isIllustrativeSample` | `boolean` | Yes | Must be `true` for hackathon sample data to indicate it is not official textbook material. |
| `contentNotice` | `string` | Yes | Explicit disclaimer explaining the illustrative nature of the dataset. |
| `offlineReady` | `boolean` | Yes | Indicates whether the bundle is self-contained for offline storage (`true`). |
| `externalDependencies` | `array<string>` | Yes | Must be empty (`[]`) for offline-ready bundles. |
| `lessons` | `array<Lesson>` | Yes | Ordered list of `Lesson` objects conforming to Section 2. |

---

## 2. Lesson Object Schema

Every object inside `lessons[]` must follow the exact same structure regardless of language.

| Field | Type | Required | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `lessonId` | `string` | Yes | **Globally unique** identifier (e.g., `"SCI-G8-EN-001"`, `"SCI-G8-TE-001"`). |
| `translationGroupId` | `string` | Yes | Shared identifier linking equivalent lessons across languages (e.g., `"SCI-G8-PHOTOSYNTHESIS"`). |
| `schemaVersion` | `string` | Yes | Semantic version matching the bundle (`"1.0.0"`). |
| `grade` | `integer` | Yes | Target school class/grade (e.g., `8`). |
| `subject` | `string` | Yes | Canonical subject name (e.g., `"Science"`). |
| `topic` | `string` | Yes | Topic name in the lesson's language (or bilingual label where appropriate). |
| `language` | `string` | Yes | Human-readable language name (`"English"` or `"Telugu"`). |
| `languageCode` | `string` | Yes | ISO 639-1 code (`"en"` or `"te"`). |
| `title` | `string` | Yes | Student-facing lesson headline. |
| `shortDescription` | `string` | Yes | Concise 1–2 sentence preview for lesson cards. |
| `difficulty` | `string` | Yes | Difficulty tier label (e.g., `"Class 8 - Foundation"`). |
| `estimatedMinutes` | `integer` | Yes | Positive integer estimating reading + quiz time in minutes. |
| `isIllustrativeSample` | `boolean` | Yes | `true` for sample content (not official textbook material). |
| `contentNotice` | `string` | Yes | Localized disclaimer displayed with the lesson. |
| `offlineReady` | `boolean` | Yes | Must be `true`. |
| `requiresInternet` | `boolean` | Yes | Must be `false`. |
| `externalDependencies` | `array<string>` | Yes | Must be `[]`. |
| `tags` | `array<string>` | Yes | Non-empty list of lowercase search/filter tags. |
| `learningObjectives` | `array<string>` | Yes | Non-empty list of measurable learning goals. |
| `contentSections` | `array<ContentSection>` | Yes | Non-empty list of structured reading sections. |
| `keyConcepts` | `array<KeyConcept>` | Yes | Non-empty list of glossary/concept pairs. |
| `realLifeExamples` | `array<string>` | Yes | Non-empty list of everyday examples connecting the topic to real life. |
| `summary` | `string` | Yes | Concise recap paragraph of the lesson. |
| `practiceQuestions` | `array<PracticeQuestion>` | Yes | Exactly **3** practice questions for MVP lessons. |
| `version` | `string` | Yes | Content version for cache invalidation (e.g., `"1.0.0"`). |
| `last_verified_date` | `string` | Yes | ISO date (`YYYY-MM-DD`) of last educational/QA verification. |
| `offline_cache_priority` | `string` | Yes | Cache priority tier (`"high"`, `"medium"`, or `"low"`). |
| `estimated_size_bytes` | `integer` | Yes | Estimated serialized UTF-8 byte size of the lesson record. |

---

## 3. Nested Object Schemas

### 3.1 `ContentSection`
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `sectionId` | `string` | Yes | Unique within the lesson (e.g., `"sec-1"`). |
| `heading` | `string` | Yes | Section title. |
| `body` | `string` | Yes | Age-appropriate explanation text. |
| `keyPoints` | `array<string>` | Yes | Bullet takeaways for quick offline review. |

### 3.2 `KeyConcept`
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `term` | `string` | Yes | Concept or vocabulary term. |
| `definition` | `string` | Yes | Clear, student-friendly explanation. |

### 3.3 `PracticeQuestion`
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `questionId` | `string` | Yes | Unique within the lesson (e.g., `"q-1"`). |
| `type` | `string` | Yes | Question format (e.g., `"mcq"`). |
| `question` | `string` | Yes | Question prompt text. |
| `options` | `array<string>` | Yes | Exactly 4 answer choices for `"mcq"`. |
| `correctAnswerIndex` | `integer` | Yes | Zero-based index (`0` to `3`) into `options`. |
| `correctAnswer` | `string` | Yes | Exact string matching `options[correctAnswerIndex]`. |
| `explanation` | `string` | Yes | Feedback shown after answering offline. |

---

## 4. Uniqueness and Bilingual Representation Rules

- **Unique IDs:** Every lesson in `lessons[]` must have a distinct `lessonId`. Recommended convention: `<SUBJECT>-G<GRADE>-<LANG>-<SEQ>` (e.g., `SCI-G8-EN-001`, `SCI-G8-TE-001`).
- **Cross-Language Pairing:** Equivalent lessons share the same `translationGroupId` (`SCI-G8-PHOTOSYNTHESIS`) and maintain aligned section, concept, and question structures.
- **English Content (`languageCode: "en"`):** Written in clear Class 8 English; chemical formulas use Unicode subscripts (`CO₂`, `H₂O`, `C₆H₁₂O₆`, `O₂`) so no external math renderer is required offline.
- **Telugu Content (`languageCode: "te"`):** Must use valid Telugu Unicode script (`U+0C00`–`U+0C7F`) across `topic`, `title`, `shortDescription`, `contentNotice`, `learningObjectives`, `contentSections`, `keyConcepts`, `summary`, and `practiceQuestions`. Standard English scientific terms may appear in parentheses alongside Telugu terms for clarity.

---

## 5. Example Lesson Object (Abbreviated)

```json
{
  "lessonId": "SCI-G8-EN-001",
  "translationGroupId": "SCI-G8-PHOTOSYNTHESIS",
  "schemaVersion": "1.0.0",
  "grade": 8,
  "subject": "Science",
  "topic": "Photosynthesis",
  "language": "English",
  "languageCode": "en",
  "title": "Photosynthesis: How Plants Make Their Own Food",
  "shortDescription": "Learn how green plants use sunlight, water, and carbon dioxide to prepare glucose and release oxygen.",
  "difficulty": "Class 8 - Foundation",
  "estimatedMinutes": 15,
  "isIllustrativeSample": true,
  "contentNotice": "Illustrative sample content created for the VidyaSetu hackathon prototype. This is not official textbook material.",
  "offlineReady": true,
  "requiresInternet": false,
  "externalDependencies": [],
  "tags": ["science", "photosynthesis", "class-8", "english"],
  "learningObjectives": [
    "Define photosynthesis and explain why green plants are called autotrophs."
  ],
  "contentSections": [
    {
      "sectionId": "sec-1",
      "heading": "1. What Is Photosynthesis?",
      "body": "Green plants prepare their own food using sunlight, water, and carbon dioxide.",
      "keyPoints": [
        "Photosynthesis happens mainly in green leaves."
      ]
    }
  ],
  "keyConcepts": [
    {
      "term": "Chlorophyll",
      "definition": "The green pigment found in chloroplasts that absorbs sunlight energy."
    }
  ],
  "realLifeExamples": [
    "A potted plant near a sunny window grows greener than one kept in the dark."
  ],
  "summary": "Green plants make glucose and release oxygen using sunlight, water, and carbon dioxide.",
  "practiceQuestions": [
    {
      "questionId": "q-1",
      "type": "mcq",
      "question": "Which gas do green plants take in from the air through stomata?",
      "options": ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"],
      "correctAnswerIndex": 2,
      "correctAnswer": "Carbon dioxide",
      "explanation": "Carbon dioxide (CO₂) enters leaves through stomata during photosynthesis."
    }
  ]
}
```
