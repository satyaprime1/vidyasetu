# VidyaSetu – Project Requirements Specification

> **Learning that continues, even when the internet doesn't.**

| Metadata | Details |
| :--- | :--- |
| **Project Name** | VidyaSetu – Offline-First AI Learning Companion |
| **Team** | HEXO ELITE |
| **Hackathon Phase** | Round 1 – Requirements & Sample Learning Content |
| **Document Owner** | Sai Harshini Eemani (Content, AI Integration, Testing, QA & Documentation) |
| **Version** | 1.0 |
| **Status** | Draft for Team Review & MVP Implementation |

---

## 1. Project Overview and Problem Statement

### 1.1 Project Overview
**VidyaSetu** is a lightweight, offline-first Progressive Web App (PWA) designed to help regional-language school students continue structured learning, track progress, and view learning insights without relying on continuous internet connectivity. When a connection becomes available, locally stored progress synchronizes safely with the backend server, and students can access a Telugu-friendly AI Learning Assistant for doubt clarification and concept reinforcement.

### 1.2 Problem Statement
Many digital education platforms assume stable broadband connectivity, modern devices, and English fluency. In rural and low-connectivity regions, students frequently experience dropped connections, intermittent mobile data, strict data caps, and limited access to quality regional-language explanations. As a result:

- Lessons fail to load mid-session during network outages.
- Student quiz attempts and reading progress are lost if a request fails while offline.
- Reconnecting after offline study can cause duplicate records or overwrite newer progress.
- Regional-language learners (such as Telugu-medium students) struggle when explanations are available only in complex English.

VidyaSetu addresses these gaps by storing learning content and progress locally first, synchronizing safely when online, and integrating bilingual/Telugu AI assistance with clear offline fallback messaging.

---

## 2. Target Users and Challenges in Low-Connectivity Areas

### 2.1 Target Users
| User Group | Description | Primary Needs |
| :--- | :--- | :--- |
| **Primary Users – School Students (Initial focus: Class 8)** | Telugu-medium and English-medium students in semi-urban, rural, or low-bandwidth households using shared or entry-level smartphones/laptops. | Reliable offline lessons, simple language explanations, self-paced practice questions, saved progress, and quick doubt resolution. |
| **Secondary Users – Teachers & Mentors** | Educators supporting students with intermittent home internet access. | Visibility into completed lessons, practice accuracy, and topics needing revision once student progress syncs. |
| **Secondary Users – Parents / Guardians** | Caregivers monitoring study continuity on shared family devices. | Lightweight, data-saving app behavior and clear progress summaries without complex setup. |

### 2.2 Key Challenges in Low-Connectivity Environments
- **Intermittent and Unreliable Networks:** Frequent switching between 2G/3G/4G and complete outages interrupts streaming content and online forms.
- **High Data Cost & Low Quotas:** Repeatedly fetching heavy web assets or videos consumes prepaid mobile data quickly.
- **Constrained Hardware:** Low-RAM smartphones with limited storage cannot comfortably run bloated native apps or heavy media bundles.
- **Language Barriers:** Limited availability of accurate, age-appropriate Science and core-subject explanations in Telugu Unicode script.
- **Progress Loss & Device Sharing:** Lost quiz submissions discourage learners, and shared devices require deterministic, conflict-safe state handling.
- **Power Interruptions:** Unexpected browser closes or battery drain during offline sessions demand immediate local persistence.

---

## 3. Project Objectives

1. **Ensure Uninterrupted Offline Learning:** Enable students to open, read, and practice downloaded lessons with zero active internet connection.
2. **Persist Progress Locally and Immediately:** Record lesson completion, reading status, and practice quiz attempts on-device before any network call.
3. **Provide Conflict-Safe Synchronization:** Synchronize offline activity to the backend reliably when connectivity returns, preventing duplicate entries and accidental overwrites.
4. **Support Regional-Language Comprehension:** Deliver consistent English and Telugu lesson content alongside a Telugu-capable AI Learning Assistant when online.
5. **Surface Actionable Learning Insights:** Help students and reviewers identify completed lessons, quiz accuracy, study time, and topics requiring revision.
6. **Maintain Lightweight, Accessible Performance:** Keep payloads compact, mobile-friendly, and fast on low-bandwidth networks and entry-level devices.
7. **Deliver a Clean, Testable MVP:** Produce modular documentation, validated sample data, and clear QA criteria suitable for a 24-hour hackathon build.

---

## 4. Functional Requirements

> **Priority Legend:** `Must` = Required for MVP | `Should` = High value if time permits | `Could` = Stretch goal

### 4.1 Offline Learning Vault
| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| `FR-1.1` | Store lesson packages locally in IndexedDB using a consistent JSON schema. | Must | Sample English and Telugu lessons remain readable after page reload with the network disabled. |
| `FR-1.2` | Support browsing and filtering lessons by grade, subject, topic, and language (`en` / `te`). | Must | Users can switch between available English and Telugu lessons cleanly without network calls. |
| `FR-1.3` | Render structured lesson sections, key concepts, summary, estimated learning time, and illustrative-content disclaimer. | Must | All required lesson fields display accurately, including proper Telugu Unicode font rendering. |
| `FR-1.4` | Cache core application shell assets via a Service Worker for offline startup. | Must | Reloading the app while offline loads the UI shell and cached lessons without a browser error page. |
| `FR-1.5` | Display an explicit offline/online connectivity indicator in the UI. | Should | Status updates when the browser transitions between online and offline states. |

### 4.2 Local Progress Engine
| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| `FR-2.1` | Track lesson status (`not_started`, `in_progress`, `completed`) locally in IndexedDB. | Must | Opening or completing a lesson updates local storage immediately and survives refreshes. |
| `FR-2.2` | Allow students to attempt practice questions offline and receive instant feedback with explanations. | Must | Selecting answers evaluates correctness client-side using stored lesson data and displays the explanation. |
| `FR-2.3` | Persist quiz attempts, scores, time spent, and UTC timestamps locally with a unique `eventId` / `attemptId`. | Must | Every completed attempt is saved in a local pending-sync queue without requiring internet access. |
| `FR-2.4` | Retain local progress if a browser tab closes or restarts before syncing. | Must | Reopening the app restores latest lesson statuses and queued unsynced events. |

### 4.3 Conflict-Safe Synchronization
| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| `FR-3.1` | Maintain a local outbound sync queue for unsynced progress and quiz-attempt events. | Must | Unsynced events display a pending count/state until acknowledged by the Flask backend. |
| `FR-3.2` | Automatically or manually trigger sync when connectivity is restored. | Must | Clicking "Sync Now" (or automatic reconnect hook) pushes queued events to the backend API and updates sync state. |
| `FR-3.3` | Enforce idempotency on the backend using client-generated unique event IDs. | Must | Re-sending the same event payload multiple times does not create duplicate rows in SQLite. |
| `FR-3.4` | Apply deterministic conflict resolution rules when merging local and server state. | Must | Quiz attempts merge as append-only records; lesson completion uses monotonic precedence (`completed` > `in_progress` > `not_started`) and latest UTC timestamp for tie-breaking mutable fields. |
| `FR-3.5` | Handle partial failures gracefully and retain failed events for retry. | Should | Failed items remain queued with error metadata; successfully acknowledged items are marked `synced`. |

### 4.4 Telugu AI Learning Assistant
| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| `FR-4.1` | Provide a dedicated Q&A interface allowing students to ask topic questions in Telugu or English. | Must | Students can submit text questions tied to the active lesson context. |
| `FR-4.2` | Route AI requests through the Flask backend using a provider-agnostic adapter (Google Gemini default, Groq-compatible fallback/interface). | Must | API keys remain strictly server-side in environment variables; switching providers does not require frontend changes. |
| `FR-4.3` | Ground responses in the active lesson's grade level (Class 8), language, and key concepts. | Must | Responses to Telugu prompts reply in clear, age-appropriate Telugu Unicode script; English prompts reply in clear English. |
| `FR-4.4` | Gracefully degrade when offline or when AI API limits/errors occur. | Must | While offline, the assistant displays a clear message explaining AI requires connectivity and points students to offline key concepts/summary. |
| `FR-4.5` | Include quick-prompt suggestions (e.g., "Explain simply", "Give a daily-life example", "Quiz me"). | Should | Tapping a suggested prompt populates and sends a structured query when online. |

### 4.5 Learning Insights
| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| `FR-5.1` | Display summary metrics derived from local/synced progress (lessons completed, average quiz score, total estimated study time). | Must | Dashboard updates immediately after completing a lesson or quiz offline, without waiting for the server. |
| `FR-5.2` | Highlight strong topics and topics needing revision based on practice accuracy. | Must | Topics with lower accuracy are surfaced with a clear "Review Recommended" indicator. |
| `FR-5.3` | Show synchronization status summary (last synced timestamp, pending local updates). | Should | Students can verify whether their latest offline progress has been backed up to the server. |
| `FR-5.4` | Provide per-lesson attempt history showing score progression over time. | Could | Users can view past quiz attempts for a selected lesson. |

---

## 5. Non-Functional Requirements

| Category | ID | Requirement & Engineering Target |
| :--- | :--- | :--- |
| **Offline Accessibility** | `NFR-1` | Core learning workflows (browsing cached lessons, reading content, taking practice quizzes, viewing local insights) must function 100% offline after initial load/seed. No external CDN, font API, or runtime internet fetch may block core lesson rendering. |
| **Lightweight Performance** | `NFR-2` | Keep JSON lesson payloads compact (target < 50 KB per lesson bundle for text-based lessons). Avoid heavy video or unoptimized images in MVP. Target fast cold start (< 3 s on typical mobile broadband / cached local launch < 1 s). |
| **Data Consistency** | `NFR-3` | All offline writes must complete atomically in IndexedDB before updating UI sync status to `saved`. Backend sync endpoints must enforce unique `eventId` constraints in SQLite to guarantee idempotent, duplicate-free ingestion across retries. |
| **Responsive Design** | `NFR-4` | Support mobile-first viewports starting at 360px width through tablet and desktop screens without horizontal overflow or clipped Telugu glyphs. Ensure readable line height for Telugu vowel signs/conjuncts. |
| **Usability & Clarity** | `NFR-5` | Use clear navigation, simple iconography paired with text labels, high-contrast typography, and plain-language error/offline states. Keep age-appropriate phrasing for Class 8 learners. |
| **Security & Privacy** | `NFR-6` | Never expose Gemini/Groq API keys in client-side code or Git commits. Validate and sanitize incoming API payloads on the Flask backend. Avoid collecting unnecessary personally identifiable information in the MVP. |
| **Maintainability** | `NFR-7` | Enforce a strict, versioned JSON schema (`schemaVersion`) shared between `sample_data/lessons.json`, IndexedDB stores, and Flask/SQLite models. |

---

## 6. Proposed Technology Stack

| Layer | Technology | Role & Rationale |
| :--- | :--- | :--- |
| **Frontend UI** | **React + Vite** *(with Tailwind CSS)* | Fast development server, optimized small production bundle, component reusability, and responsive utility styling suitable for mobile-first PWAs. |
| **Offline Storage** | **IndexedDB** | Structured, asynchronous browser storage capable of holding lesson JSON objects, progress state, and pending sync queues reliably across reloads. |
| **Offline Runtime** | **PWA + Service Workers** | Enables app installability, asset precaching, and offline launch without relying on an app store. |
| **Backend API** | **Python Flask** | Lightweight REST API framework ideal for rapid hackathon iteration, sync endpoints, payload validation, and AI proxy routing. |
| **Server Database** | **SQLite** | Zero-configuration, file-based relational database supporting ACID transactions and unique constraints for idempotent sync storage. |
| **AI Integration** | **Google Gemini / Groq-Compatible Adapter** | Backend-hosted LLM integration enabling Telugu and English explanations, summaries, and Q&A. Using an adapter interface allows seamless switching between Gemini (primary, per project README) and Groq-compatible OpenAI-style endpoints without modifying frontend code. |

---

## 7. Basic Application Workflow

```mermaid
flowchart TD
    A["Initial Load (Online)"] --> B["Service Worker Caches App Shell"]
    B --> C["Seed Lesson Vault in IndexedDB"]
    C --> D{"Network Available?"}
    D -- "Offline" --> E["Open Cached English / Telugu Lesson"]
    D -- "Online" --> E
    E --> F["Read Sections & Practice Quiz"]
    F --> G["Save Progress & Event Queue in IndexedDB"]
    G --> H["Update Local Learning Insights Dashboard"]
    H --> I{"User Action / Connectivity"}
    I -- "Ask Doubt (Online)" --> J["Flask AI Adapter (Gemini / Groq-compatible)"]
    J --> K["Display Grounded Telugu / English Answer"]
    I -- "Ask Doubt (Offline)" --> L["Show Offline Notice + Cached Key Concepts"]
    I -- "Reconnect / Sync Now" --> M["POST Queued Events to Flask API"]
    M --> N["Idempotent Conflict-Safe Merge into SQLite"]
    N --> O["Mark Events Synced & Update Sync Timestamp"]
```

### Step-by-Step Summary
1. **First Load & Caching:** When the user visits VidyaSetu online, the Service Worker caches the app shell and loads lesson bundles (such as `sample_data/lessons.json`) into IndexedDB.
2. **Offline-First Study:** The student selects a grade/language (`English` or `Telugu`), reads structured content, reviews key concepts, and answers practice questions directly from local storage.
3. **Local Progress Recording:** Every status update and quiz attempt is immediately written to IndexedDB with a unique event ID, UTC timestamp, and `pending` sync state.
4. **Immediate Insights:** The Learning Insights view reads local state right away so students always see up-to-date completion and accuracy stats.
5. **AI Doubt Resolution:** When online, questions go to the Flask backend AI proxy, which injects active lesson context and returns an age-appropriate Telugu or English reply. When offline, the app gracefully redirects learners to local key concepts and summaries.
6. **Conflict-Safe Sync:** Upon reconnection (or manual trigger), queued events are posted to Flask, deduplicated by `eventId`, merged deterministically into SQLite, and acknowledged back to the client.

---

## 8. MVP Deliverables

| Workstream | Round 1 / MVP Deliverable | Status / Scope |
| :--- | :--- | :--- |
| **Documentation & Requirements** | `docs/requirements.md` defining scope, FR/NFRs, architecture workflow, testing plan, and schema contract. | Round 1 (Assigned) |
| **Sample Learning Content** | `sample_data/lessons.json` containing 2 validated, schema-aligned Class 8 Science lessons (English & Telugu) with 3 practice questions each. | Round 1 (Assigned) |
| **Frontend PWA (Team Integration)** | React + Vite + Tailwind app with Offline Vault, Lesson Reader, Practice Quiz UI, Insights Dashboard, and Service Worker caching. | Round 2 Integration |
| **Backend & Sync API (Team Integration)** | Python Flask API with SQLite persistence, lesson serving/seeding, idempotent sync endpoints, and conflict-safe merge logic. | Round 2 Integration |
| **AI Assistant Integration** | Flask AI proxy endpoint supporting Google Gemini with a Groq-compatible interface, Telugu prompting, and offline fallback UX. | Round 2 Integration |
| **QA & Verification** | Automated JSON validation, offline simulation tests, sync conflict tests, and Telugu rendering checks. | Round 1–2 Ongoing |

---

## 9. Testing Requirements

To guarantee reliability under low-connectivity hackathon demo conditions, the MVP should be verified against the following test matrix:

| Test Area | Test Scenarios | Expected Result |
| :--- | :--- | :--- |
| **Sample Data Validation** | JSON syntax check, required fields check, unique `lessonId`, identical schema across lessons, Telugu Unicode character check, no external URLs. | `sample_data/lessons.json` passes automated validation with zero errors. |
| **Offline Vault & PWA** | Load app online once, disable network (DevTools Offline / Airplane Mode), reload app, open English and Telugu lessons. | App shell and both lessons render completely with no failed critical requests. |
| **Local Progress Persistence** | Complete Lesson 1 quiz while offline, refresh browser, close and reopen tab. | Completion status, score, and pending sync event persist intact in IndexedDB. |
| **Conflict-Safe Sync & Idempotency** | (a) Re-send identical sync payload twice. (b) Submit conflicting statuses (`in_progress` vs `completed`) with different timestamps. (c) Simulate network drop mid-sync. | (a) Zero duplicate SQLite rows. (b) `completed` status wins deterministically. (c) Failed items remain queued and retry cleanly. |
| **Telugu Unicode & Rendering** | Inspect Telugu script across Chrome desktop, mobile viewport (360px), and Android devices. | All Telugu glyphs, conjuncts, and subscripts (`CO₂`, `H₂O`, `C₆H₁₂O₆`) render legibly without tofu boxes or clipping. |
| **AI Assistant & Fallback** | (a) Ask a Class 8 Photosynthesis question in Telugu while online. (b) Ask while offline. (c) Simulate missing API key / rate limit. | (a) Returns accurate, simple Telugu reply grounded in lesson concepts. (b) & (c) Show friendly fallback guidance without crashing. |
| **Learning Insights Accuracy** | Complete quizzes with mixed scores (e.g., 1/3, 3/3). | Average accuracy, completed count, study time, and "Review Recommended" flags calculate correctly. |
| **Responsive & Usability Check** | Test layout at 360px, 768px, and 1280px widths; verify keyboard/touch targets. | No horizontal overflow; interactive buttons and quiz options remain easy to tap and read. |

---

## 10. Future Enhancements

The following features are intentionally out of scope for the hackathon MVP and planned for future iterations:

- **Expanded Curriculum & Multi-Grade Support:** Add more subjects (Mathematics, Social Studies) and grades (Classes 6–10) aligned with reviewed state/national syllabi.
- **Additional Indian Regional Languages:** Extend bilingual content and AI tutoring to Hindi, Tamil, Kannada, and Marathi.
- **Voice Input & Text-to-Speech (TTS):** Enable regional-language read-aloud and voice queries for improved accessibility.
- **Background Sync API & Delta Bundles:** Automatically download small compressed lesson diffs when on Wi-Fi or unmetered networks.
- **Teacher & School Analytics Portal:** Multi-student classroom dashboards showing aggregated topic mastery and attendance/activity trends.
- **Spaced-Repetition Revision Engine:** Smart offline quiz reminders targeting concepts where a student previously scored poorly.
- **Local/On-Device Small Language Models (SLMs):** Explore lightweight quantized models or cached FAQ embeddings for limited offline Q&A.
- **Multi-Profile Shared Device Support:** Lightweight PIN-based student profiles so siblings sharing one phone keep separate progress histories.

---

## Appendix A: Sample Lesson Data Contract (`sample_data/lessons.json`)

Both lessons in `sample_data/lessons.json` conform to a single offline-ready schema (`schemaVersion: "1.0.0"`). Key top-level lesson fields:

- `lessonId` (string, unique) – e.g., `SCI-G8-EN-001`, `SCI-G8-TE-001`
- `translationGroupId` (string) – pairs equivalent lessons across languages (`SCI-G8-PHOTOSYNTHESIS`)
- `schemaVersion` (string) – semantic schema version for storage migrations
- `grade` (integer) – class level (`8`)
- `subject` (string) – canonical subject name (`"Science"`)
- `topic` (string) – lesson topic name
- `language` / `languageCode` (string) – display language and ISO code (`"en"`, `"te"`)
- `title` (string) – lesson headline
- `shortDescription` (string) – concise preview text
- `difficulty` (string) – target complexity tier
- `estimatedMinutes` (integer) – estimated learning time in minutes
- `isIllustrativeSample` (boolean) & `contentNotice` (string) – explicit disclaimer that content is illustrative sample material, not official textbook text
- `offlineReady` (boolean), `requiresInternet` (boolean), `externalDependencies` (array) – explicit offline capability flags
- `tags` (array of strings) – search/filter metadata
- `learningObjectives` (array of strings)
- `contentSections` (array of `{ sectionId, heading, body, keyPoints }`)
- `keyConcepts` (array of `{ term, definition }`)
- `summary` (string)
- `practiceQuestions` (array of 3 `{ questionId, type, question, options, correctAnswerIndex, correctAnswer, explanation }`)
