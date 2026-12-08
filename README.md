# Legal Metrology Packaged Commodity Compliance Scanner

An AI-assisted system that scans photos of packaged-commodity labels, extracts the printed declarations with OCR, and checks them against the **Legal Metrology (Packaged Commodities) Rules, 2011** and their amendments, entirely locally, with **no external API and no API key**.

> **Status at a glance:** Steps 1 to 3 of the pipeline (image upload, OCR, rule dataset, local semantic compliance matching, on-screen report) are built and working. Persistence, authentication, dashboards, PDF export and physical font-size measurement are designed but **not yet built**. Section 12 is a precise, honest status table. Section 13 lists known limitations.

---

## Table of contents

1. [Problem statement](#1-problem-statement)
2. [Why this matters (background and context)](#2-why-this-matters-background-and-context)
3. [Objectives and expected outcomes](#3-objectives-and-expected-outcomes)
4. [Solution overview](#4-solution-overview)
5. [System architecture](#5-system-architecture)
6. [Technology stack](#6-technology-stack)
7. [Project structure](#7-project-structure)
8. [The legal rule dataset](#8-the-legal-rule-dataset)
9. [How each component works](#9-how-each-component-works)
10. [API reference](#10-api-reference)
11. [Installation and running](#11-installation-and-running)
12. [Functional requirements: status matrix](#12-functional-requirements-status-matrix)
13. [Known limitations and honest caveats](#13-known-limitations-and-honest-caveats)
14. [Roadmap](#14-roadmap)
15. [Field research plan (citizen survey and live audit)](#15-field-research-plan-citizen-survey-and-live-audit)
16. [Testing and verification performed](#16-testing-and-verification-performed)
17. [Troubleshooting](#17-troubleshooting)
18. [Glossary](#18-glossary)
19. [Source documents and references](#19-source-documents-and-references)

---

## 1. Problem statement

Packaged commodities are sold across India through retail stores, supermarkets and e-commerce platforms. Under the **Legal Metrology Act, 2009** and the **Legal Metrology (Packaged Commodities) Rules, 2011**, every packaged commodity must carry mandatory declarations in a prescribed format and manner, including:

- Name and address of the manufacturer / packer / importer
- Net quantity
- Maximum Retail Price (MRP)
- Month and year of manufacture / packing / import
- Consumer care details
- Other prescribed declarations (for example country of origin for imported goods)

These declarations exist to ensure **transparency, fair trade practices and consumer protection**.

### The difficulty

Because of the sheer volume and variety of packaged products in the market, **manual inspection by enforcement agencies is slow, resource-intensive and inconsistent**. Non-compliance is frequently observed, for example:

- Missing declarations
- Incorrect or too-small font sizes
- Improper MRP declarations
- Misleading or non-standard wording
- Missing country-of-origin information on imported or online-listed products

### The task

Develop a software application that can **scan packaged-commodity labels, product images and product information** and automatically assess compliance with the Legal Metrology (Packaged Commodities) Rules, 2011. The system should be able to:

| # | Required capability |
|---|---|
| 1 | Scan and analyze images of packaged commodities |
| 2 | Detect mandatory declarations prescribed under Legal Metrology rules |
| 3 | Check correctness, completeness and placement of declarations |
| 4 | Identify missing or non-compliant declarations |
| 5 | Check readability and font-size requirements |
| 6 | Generate compliance reports and violation summaries |
| 7 | Maintain a repository of scanned products and compliance history |
| 8 | Provide dashboards for enforcement officials |

### Expected solution (as specified)

- A user-friendly web and/or mobile application
- Automated extraction and validation of mandatory declarations
- Rule-based compliance checking for the 2011 Rules
- Digital compliance reports in PDF and editable formats
- A dashboard for monitoring inspections, violations and product compliance
- Search and retrieval of previously scanned products and reports
- Technical documentation describing architecture and deployment

### Key functional requirements (as specified)

1. Image upload and product scanning functionality
2. Extraction of declarations from labels and packaging, and detection of mandatory declarations
3. Font size and readability analysis
4. Detection of missing, misleading or non-standard declarations
5. Generation of compliance / non-compliance reports
6. Attachment of photographs and supporting evidence
7. Repository of scanned products and inspection history
8. Role-based user access and secure authentication
9. Dashboard for monitoring compliance status and enforcement activities
10. Export of reports to PDF and editable formats

### Design constraint added by the project team

The semantic analysis must be **self-contained**: it should match the *meaning* of the legal rule text against the *meaning* of the text extracted from images **without calling any external API and without needing an API key**.

---

## 2. Why this matters (background and context)

- **Scale:** A single enforcement officer cannot read every label on every shelf. Automated first-pass screening lets officers spend time on actual violations.
- **Rules change often.** In the supplied gazette notifications alone, the Packaged Commodities Rules were amended repeatedly between 2025 and 2026 (see Section 8). A hard-coded checker goes stale quickly. This project keeps the law in a **versioned JSON dataset** so updates are data changes, not code rewrites.
- **E-commerce:** Violations also occur online. Recent amendments require e-commerce entities to expose a searchable and sortable country-of-origin filter for imported products.
- **Citizen visibility:** Consumers can already complain through the National Consumer Helpline, but most never check labels or know how to complain. A scanning tool narrows that gap (see Section 15 for how this is being validated).

---

## 3. Objectives and expected outcomes

### Primary objective
Build an end-to-end pipeline that turns a **photo of a label** into a **structured compliance report**, with each verdict traceable to a specific legal rule and to specific text on the label.

### Outcomes delivered so far

| Outcome | Description | Where it lives |
|---|---|---|
| **O1. Label image upload** | Browser UI to choose or capture a label photo and preview it | `index.html`, `app.js` |
| **O2. OCR text extraction** | Every text fragment on the label returned with confidence, bounding box and pixel height | `app.py` (`/api/scan`) |
| **O3. Dot-matrix print handling** | Pre-processing that merges dot-matrix characters (common for batch/MRP stamping) so OCR can read them | `app.py` (erosion block) |
| **O4. Machine-readable rule dataset** | 11 rule objects built from 7 gazette notifications, with effective dates, status, severity, applicability and source citations | `legal_metrology_rules.json` |
| **O5. Source verification manifest** | Proof of which PDF contained what, including a duplicate file and a mislabeled file | `meta.source_documents_verified` inside the JSON |
| **O6. Gap register** | Explicit list of provisions that could not be verified from the supplied documents | `gaps_requiring_source_documents` inside the JSON |
| **O7. Local semantic matcher** | Embedding-based comparison of rule meaning vs label text, offline, keyless | `semantic_engine.py` |
| **O8. Rule-applicability filter** | Skips expired, future-dated, back-office-only and category-specific rules automatically | `compliance_engine.py`, `semantic_engine.py` |
| **O9. Deterministic checks** | Forbidden-term detection (instant, no model) | `compliance_engine.py` |
| **O10. Structured field extraction** | MRP, net quantity, manufacture/import date, consumer care and country of origin pulled out with regex | `semantic_engine.py` (`extract_fields`) |
| **O11. Compliance report API** | `/api/analyze` returns summary, extracted fields and per-rule findings | `app.py` |
| **O12. On-screen compliance report** | Colour-coded verdict badge, extracted-fields grid, findings sorted violations-first, with matched label text and similarity score as evidence | `index.html`, `app.js` |
| **O13. Startup warm-up** | Embedding model and rule vectors pre-loaded before the first request | `app.py`, `compliance_engine.py` |
| **O14. Field research plan** | Citizen survey design and live-audit method for presenting ground-reality evidence | Section 15 |

### Outcomes designed but not yet built
Persistent repository, evidence attachments, authentication and roles, dashboards, PDF and editable export, and physical font-size measurement. See Sections 12 and 14.

---

## 4. Solution overview

The solution is a **pipeline of stages, ordered cheapest and most certain first**:

1. **Capture:** the user uploads a label photo.
2. **Read:** PaddleOCR turns pixels into text fragments with positions.
3. **Understand:** regex extraction pulls structured fields; a local embedding model compares the *meaning* of each rule against the *meaning* of label text.
4. **Check:** deterministic rules (forbidden terms), category gating and semantic matching produce a verdict per rule.
5. **Report:** the verdicts are summarized and displayed with evidence.

### Design principles

- **Local and keyless.** No data leaves the machine after one-time model downloads. This matters for enforcement agencies handling inspection data.
- **Data-driven law.** Rules live in JSON with effective dates and statuses. Adding an amendment means adding an object.
- **Explainable.** Every finding shows the rule number, a reason, the closest matching label text and a similarity score. Officers can see *why*, not just *what*.
- **Fail visible, not silent.** Unreadable or ambiguous cases become `uncertain` (needs manual review), never silently compliant.
- **Honest scope.** Rules that cannot be judged from a photo (registration records, e-commerce platform features) are excluded from label scans rather than faked.

---

## 5. System architecture

```
                        ┌──────────────────────────────┐
                        │  Browser (index.html + app.js)│
                        │  upload photo, choose category│
                        └───────────────┬──────────────┘
                                        │ multipart image
                                        ▼
        ┌───────────────────────────────────────────────────────────┐
        │                  FastAPI backend (app.py)                  │
        │                                                           │
        │  POST /api/scan                                           │
        │    OpenCV decode → grayscale → erode (dot-matrix fix)     │
        │    PaddleOCR → text + confidence + box + box_height_px    │
        │                                                           │
        │  POST /api/analyze   (takes the OCR items, no re-upload)  │
        │    compliance_engine.analyze_compliance()                 │
        └───────────────┬───────────────────────────────────────────┘
                        │
                        ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │ compliance_engine.py  (orchestrator)                            │
   │                                                                 │
   │  1. load rules JSON (cached)                                    │
   │  2. keep only label-checkable rules                             │
   │       (drops historical, future-dated, back-office, e-commerce) │
   │  3. category gate (e.g. pan-masala-only rule)                   │
   │  4. deterministic checks (forbidden terms)                      │
   │  5. semantic checks ───────────────┐                            │
   └────────────────────────────────────┼────────────────────────────┘
                                        ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │ semantic_engine.py  (local, offline)                            │
   │                                                                 │
   │  sentence-transformers (all-MiniLM-L6-v2)                       │
   │   • rule vectors: computed once, cached                         │
   │   • label vectors: one batched encode per scan                  │
   │   • cosine similarity → best matching label text per rule       │
   │   • below threshold → "missing"; above → regex shape check      │
   │  regex field extraction: MRP, quantity, date, care, origin      │
   └─────────────────────────────────────────────────────────────────┘
                        │
                        ▼
            JSON report → rendered in the browser

   Rule data:  legal_metrology_rules.json  (versioned, source-cited)
```

### Planned layers (not yet implemented)

```
 Repository (database) → Role-based access (auth) → Dashboard → PDF / DOCX export
```

---

## 6. Technology stack

| Layer | Technology | Purpose | Why chosen |
|---|---|---|---|
| **Backend framework** | FastAPI (Python) | HTTP API, request validation, async endpoints | Fast, typed, automatic validation, easy to extend with auth and DB later |
| **ASGI server** | Uvicorn | Runs the FastAPI app | Standard FastAPI server, supports auto-reload during development |
| **Request models** | Pydantic | Validates `/api/analyze` payloads | Ships with FastAPI; v1 and v2 both handled |
| **OCR** | PaddleOCR (`use_textline_orientation=True`, `lang="en"`) | Detect and read text, return polygons and confidence | Free, runs locally, returns bounding boxes needed for font-size analysis |
| **OCR runtime** | PaddlePaddle | Deep-learning runtime for PaddleOCR | Required dependency of PaddleOCR |
| **Image processing** | OpenCV (`cv2`) and NumPy | Decode uploads, grayscale, erosion for dot-matrix text | Standard, fast, no extra services |
| **Semantic matching** | `sentence-transformers` with `all-MiniLM-L6-v2` | Turn text into vectors; cosine similarity as "meaning closeness" | Open-source, small (about 90 MB), CPU-friendly, no API key |
| **Deterministic checks** | Python `re` (regex) | Forbidden terms, dates, currency, weights, phone numbers | Exact, instant, auditable |
| **Rule storage** | JSON file | Versioned legal rules with sources and effective dates | Human-readable, diff-friendly, easy to update |
| **Caching** | `functools.lru_cache`, in-memory dict | Load rules and model once; cache rule vectors | Avoids repeated disk reads and re-encoding |
| **Frontend** | HTML, CSS, vanilla JavaScript (`fetch`, DOM) | Upload UI and report rendering | No build step, works by opening the file |
| **Cross-origin access** | FastAPI `CORSMiddleware` | Lets the static page call the API on `localhost:8000` | Needed when the HTML is opened separately from the server |
| **Language** | Python 3.9+ (3.10+ recommended), modern JavaScript (ES2020) | | |

### Disabled on purpose
`app.py` sets `FLAGS_use_mkldnn`, `FLAGS_use_onednn`, `FLAGS_enable_pir_api` and `PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT` to `0` **before** importing PaddlePaddle. This avoids a oneDNN / PIR execution-path failure seen on some machines. Do not remove these lines or move them below the imports.

### Planned technology (roadmap)
- PostgreSQL or SQLite for the repository
- JWT authentication with role-based access control
- A charting dashboard (React, or server-rendered pages)
- `reportlab` or `weasyprint` for PDF reports; `python-docx` for editable reports

---

## 7. Project structure

Keep all of these **in the same folder**. Python imports resolve relative to where you run the server.

```
project/
├── app.py                       # FastAPI server: /api/scan, /api/analyze, startup warm-up
├── compliance_engine.py         # Orchestrator: filtering, gating, deterministic + semantic checks, report assembly
├── semantic_engine.py           # Local embedding matcher + regex field extractor
├── legal_metrology_rules.json   # Rule dataset (11 rules, sources, gaps, verification manifest)
├── index.html                   # UI: upload, category select, report layout, styling
├── app.js                       # UI logic: scan → analyze → render
└── README.md                    # This file
```

---

## 8. The legal rule dataset

`legal_metrology_rules.json` is the project's single source of legal truth.

### 8.1 Where it came from

Eight PDFs were supplied. Each was re-read, and the four scanned 2011-era files were rasterized and visually checked page by page. Result: **7 distinct gazette notifications** across 8 files.

| File | Notification | Date | What it does |
|---|---|---|---|
| `2011_rules.pdf` | G.S.R. 318(E) | 13 Apr 2011 | Inserts Rule 6(6): leftover packaging allowed until 30 Sep 2011 with corrections by stamping/sticker/online printing. **Despite its filename this is not the principal Rules.** |
| `2011.pdf` | G.S.R. 734(E) | 30 Sep 2011 | Extends the Rule 6(6) deadline to 31 Mar 2012 |
| `legal_comoditties_rules_ammendment.pdf` | G.S.R. 734(E) | 30 Sep 2011 | **Exact duplicate** of `2011.pdf` |
| `2011_3rd_amendment.pdf` | G.S.R. 832(E) | 23 Nov 2011 | Corrigendum to the Third Amendment Rules 2011 (G.S.R. 784(E), not supplied) |
| `2025.pdf` | G.S.R. 881(E) | 2 Dec 2025 | Pan masala exempted from Rule 26(a), effective 1 Feb 2026 |
| `2026_rules.pdf` | G.S.R. 128(E) | 13 Feb 2026 | Inserts Rule 6(10A): e-commerce country-of-origin filter, effective 1 Jul 2026 |
| `2026_amendment.pdf` | G.S.R. 312(E) | 27 Apr 2026 | Substitutes Rule 6(10A), effective 1 Jul 2027 |
| `2026_ammendment_3.pdf` | G.S.R. 418(E) | 29 May 2026 | Rule 4 Explanation-2 (bonded warehouses) and Rule 27 additions |

### 8.2 The 11 rule objects

| Rule ID | Provision | Plain-language requirement | Status | Checkable from a label photo? |
|---|---|---|---|---|
| `LMPC-R4-EXP2-BONDED-WHSE` | Rule 4, Explanation-2 | Importers may apply mandatory declarations at bonded warehouses of AEO Tier-2/Tier-3 operators | In force (29 May 2026) | No (process rule) |
| `LMPC-R4-EXP2-PROVISO-BEFORE-LEAVING-WHSE` | Rule 4, Explanation-2 proviso | Retail packages must carry **all** mandatory declarations before leaving the bonded warehouse | In force | **Yes** |
| `LMPC-R27-2D-DIRECTOR-NAME` | Rule 27(2)(d) | Registration must name the Director responsible for violations | In force | No (registry record) |
| `LMPC-R27-3-ANNUAL-UPDATE` | Rule 27(3) proviso | Annual online update of address, products and country of origin | In force | No (portal record) |
| `LMPC-R27-5-CERT-VALIDITY` | Rule 27(5) | Registration certificates valid until cancelled | In force | No (status rule) |
| `LMPC-R6-10A-ECOMM-COO-FILTER-V1` | Rule 6(10A), original | E-commerce entities must offer a searchable, sortable country-of-origin filter for imported products | In force 1 Jul 2026, replaced from 1 Jul 2027 | No (platform feature) |
| `LMPC-R6-10A-ECOMM-COO-FILTER-V2` | Rule 6(10A), substituted | Same obligation, restated, effective 1 Jul 2027 | Future | No (platform feature) |
| `LMPC-R26A-PAN-MASALA-EXEMPT` | Rule 26(a) proviso | Rule 26(a) does not apply to pan masala | In force (1 Feb 2026) | **Yes** (category-gated) |
| `LMPC-R6-6-PACKAGING-EXHAUST-1` | Rule 6(6), original | Leftover packaging deadline 30 Sep 2011 | Historical, expired | No |
| `LMPC-R6-6-PACKAGING-EXHAUST-2` | Rule 6(6), extended | Deadline extended to 31 Mar 2012 | Historical, expired | No |
| `LMPC-2011-3RD-AMDT-CORRIGENDUM` | Corrigendum | Wording fixes to the 2011 Third Amendment | Reference only | No |

> **Important nuance on Rule 6(10A).** Two versions exist. V1 took effect 1 July 2026. V2, which substitutes V1, only takes effect 1 July 2027. Read strictly, V1 is the operative text in the interim. The JSON records this in a `conflict_note` and recommends confirmation by a legal or compliance officer before enforcement logic relies on it.

### 8.3 Rule object schema

```json
{
  "rule_id": "LMPC-R26A-PAN-MASALA-EXEMPT",
  "rule_number": "Rule 26(a), second proviso (new)",
  "title": "Pan masala exemption from Rule 26(a)",
  "description": "Plain-language statement of the requirement",
  "applies_to": ["pan_masala"],
  "requirement": { "type": "exemption", "detail": "..." },
  "validation_hint": { "check_method": "semantic_llm", "note": "..." },
  "status": "in_force",
  "effective_date": "2026-02-01",
  "severity": "moderate",
  "source": {
    "notification": "G.S.R. 881(E)",
    "gazette_no": "795",
    "date": "2025-12-02",
    "short_title": "…",
    "file": "2025.pdf"
  }
}
```

| Field | Meaning |
|---|---|
| `status` | `in_force`, `future`, `superseded`, `historical_expired`, `historical_reference_only` |
| `validation_hint.check_method` | Routes the rule. The engine evaluates `regex`, `semantic_llm`, `semantic_embedding`. Anything else (`manual_or_registry_db`, `not_applicable_to_label_ocr`, `manual_or_metadata`) is excluded from label scans. The legacy value `semantic_llm` is kept for compatibility and is handled by the local embedding engine. |
| `applies_to` | Scope tags. `pan_masala` triggers the category gate. |
| `forbidden_terms` | Optional list. If any term appears on the label the rule is violated instantly (no model needed). |
| `severity` | `critical`, `major`, `moderate`, `informational` |

### 8.4 What is deliberately **not** in the dataset (gap register)

None of the supplied files is the principal Rules 2011 itself (**G.S.R. 202(E), 7 March 2011**). Therefore these items appeared in a pasted summary but **could not be verified from any supplied document** and are listed as placeholders with `source: null`:

- Unit sale price formats (`Rs. __ per g`, `per kg`, `per cm`, `per meter`, `per ml`, `per litre`, `per number`)
- Price stated "in Indian currency"
- Number-sold items must state number / unit / piece / pair / set
- Tax references must say "Goods and Service Tax", not VAT / TOT
- Omission of "or pre-packed or imported" from Rule 6(1)(d)
- Grouped / promotional packages: each package must independently comply
- The underlying text of Rule 26(a)
- Font size and readability requirements (commonly Rule 8)
- The baseline mandatory-declaration checklist (name and address, net quantity, MRP, manufacture/import date, consumer care)

**To close the gap, obtain:** (1) G.S.R. 202(E), 7 Mar 2011; (2) G.S.R. 784(E), 24 Oct 2011 (Third Amendment Rules 2011); (3) whichever amendment introduced the GST wording change.

---

## 9. How each component works

### 9.1 Image upload and OCR (`app.py`, `POST /api/scan`)

1. The uploaded file is read into memory and decoded with OpenCV. Invalid images return `{"status": "error", "message": "Invalid image format"}`.
2. **Dot-matrix pre-processing:** the image is converted to grayscale and eroded with a 2×2 kernel. Erosion thickens dark pixels, so the separate dots of dot-matrix prints (batch numbers, MRP stamps) merge into readable strokes. The result is converted back to 3-channel BGR because PaddleOCR prefers colour input.
3. `ocr_engine.predict(...)` returns detection polygons (`dt_polys`), recognized text (`rec_texts`) and confidence (`rec_scores`).
4. For each detection the server returns `text`, `confidence` (3 decimals), `box` (four corner points) and `box_height_px` (vertical extent of the box).

`box_height_px` is captured **now** so that font-size analysis can be added later without re-architecting.

### 9.2 Rule filtering (`compliance_engine.is_label_checkable`)

A rule is evaluated against a label only if its status is not `historical_expired`, `historical_reference_only` or `future`, **and** its `check_method` is `regex`, `semantic_llm` or `semantic_embedding`. This removes registration rules, platform rules and expired provisions, which cannot be judged from a photograph.

### 9.3 Category gate (`semantic_engine.is_applicable_to_category`)

A deterministic equality check. A rule scoped to `pan_masala` returns `not_applicable` for any other selected category. The category is a clean dropdown value, so no semantic guessing is needed. Extend `CATEGORY_ONLY_RULES` as more category-specific rules are added.

### 9.4 Deterministic checks (`run_deterministic_checks`)

If a rule has `forbidden_terms` and any appears (case-insensitive) in the label text, the rule is immediately `non_compliant` with `check_method: "regex"`. Instant, free, fully auditable.

### 9.5 Semantic matching (`semantic_engine.py`)

1. **Rule vectors:** each rule's `title + description` is embedded once and cached (`warm_rule_cache`). The cache is filled at server startup.
2. **Label vectors:** all OCR text fragments for the scan are embedded in **one batched call**.
3. **Similarity:** cosine similarity between a rule vector and every label vector. The highest-scoring fragment is the *best match*.
4. **Thresholding:** if the best score is below `SIMILARITY_THRESHOLD` (0.42), the declaration is treated as **missing**, so the finding is `non_compliant`.
5. **Shape check:** if the match clears the threshold, regex patterns (currency amount, date, weight/volume, phone/web) confirm the matched text has the expected shape. For `presence_all` and `conditional_process` rules with no structured hit the result is `uncertain`; otherwise `compliant`.
6. Every finding stores `matched_text` and `similarity` so a human can verify the reasoning.

Why embeddings: "For queries call 1800-XXX-XXXX" and "consumer care details" share no words but are close in meaning. A keyword matcher misses that; a sentence-embedding model catches it.

### 9.6 Structured field extraction (`extract_fields`)

Regular expressions pull the first occurrence of each of these from the joined label text, returning `null` if absent:

| Field | Pattern idea |
|---|---|
| `mrp` | "MRP" or "Maximum Retail Price" followed by an amount (₹, Rs., INR) |
| `net_quantity` | A number followed by g, kg, ml, l, litre, gram, kilogram, gm |
| `mfg_or_import_date` | Mfg / Pkd / Packed / Manufactured / Imported followed by `DD/MM/YYYY`, `MM/YYYY` or `Mon YYYY` (hyphen and dot variants supported) |
| `consumer_care` | "Consumer care", "Customer care", "Helpline", "Toll-free" and trailing text |
| `country_of_origin` | "Country of origin" or "Made in" and trailing text |

### 9.7 Report assembly

Findings from all three tiers are merged, each tagged with `severity` and `rule_number`. Overall status:

- `non_compliant` if any finding is non-compliant
- else `needs_review` if any finding is uncertain
- else `compliant`

### 9.8 Frontend (`index.html`, `app.js`)

- Two-step orchestration: **scan first** (fast, local), then **analyze** using the OCR result already in memory. No image re-upload, no second OCR pass, and a failed analysis can be retried without rescanning.
- Findings are sorted: non-compliant, uncertain, compliant, not applicable.
- Each finding shows a status pill, rule title and number, the reason, and the closest label text with similarity percentage.
- All dynamic text is HTML-escaped before display (guards against injected content from OCR text).
- Raw OCR JSON is kept in a collapsible block for debugging.

### 9.9 Efficiency measures

| Measure | Effect |
|---|---|
| Rules JSON cached with `lru_cache` | Disk is read once per process |
| Embedding model cached with `lru_cache` | Model loads once |
| Rule vectors cached and warmed at startup | Zero rule-encoding cost per scan |
| One batched `encode()` for all label text | One model call per scan, not one per fragment or rule |
| Cheap checks first (category gate, forbidden terms) | Embeddings only run for rules that still need them |
| Scan and analyze are separate endpoints | No repeated OCR; independent retry |

---

## 10. API reference

Base URL: `http://localhost:8000` (CORS is open to all origins in this development setup).

### `POST /api/scan`

Multipart form with a `file` field (image).

```json
{
  "status": "success",
  "total_detections": 3,
  "results": [
    {
      "text": "MRP Rs. 199.00",
      "confidence": 0.973,
      "box": [[40,22],[210,22],[210,48],[40,48]],
      "box_height_px": 26
    }
  ]
}
```

Error: `{"status": "error", "message": "Invalid image format"}`

### `POST /api/analyze`

JSON body:

```json
{
  "extracted_items": [
    { "text": "MRP Rs. 199.00", "confidence": 0.97, "box": null, "box_height_px": 26 }
  ],
  "product_category": "pan_masala"
}
```

`product_category` values used by the UI: `general`, `imported`, `pan_masala`, `e-commerce_listing`. Currently only `pan_masala` changes behaviour.

Response:

```json
{
  "status": "success",
  "report": {
    "extracted_fields": {
      "mrp": "MRP Rs. 199.00",
      "net_quantity": "250g",
      "mfg_or_import_date": "Mfg Date: 05/2026",
      "consumer_care": "Consumer Care: 1800-123-4567",
      "country_of_origin": "Made in India"
    },
    "findings": [
      {
        "rule_id": "LMPC-R4-EXP2-PROVISO-BEFORE-LEAVING-WHSE",
        "rule_number": "Rule 4, Explanation-2, proviso",
        "title": "All mandatory declarations must be complete before leaving bonded warehouse",
        "status": "compliant",
        "severity": "critical",
        "reason": "Found matching declaration: \"…\" (similarity 0.61).",
        "matched_text": "…",
        "similarity": 0.61,
        "check_method": "semantic_embedding"
      }
    ],
    "summary": {
      "total_rules_checked": 2,
      "non_compliant_count": 0,
      "uncertain_count": 0,
      "overall_status": "compliant"
    }
  }
}
```

Finding `status` values: `compliant`, `non_compliant`, `uncertain`, `not_applicable`.
Finding `check_method` values: `regex`, `semantic_embedding`, `category_gate`.

Error: `{"status": "error", "message": "Compliance check failed: …"}`

---

## 11. Installation and running

### Prerequisites
- Python 3.9+ (3.10+ recommended)
- Internet access **once**, for PaddleOCR model files and the sentence-transformers model (about 90 MB, public, no account or key). After that the system works offline.
- A few GB of disk for PaddlePaddle and PyTorch (a dependency of sentence-transformers).

### Install

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install fastapi "uvicorn[standard]" python-multipart pydantic
pip install paddlepaddle paddleocr
pip install opencv-python numpy
pip install sentence-transformers
```

### Run the backend

```bash
python app.py
# or
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

On startup the server loads the embedding model and encodes the rules, so the first start takes longer than later requests.

### Open the UI

Open `index.html` directly in a browser, or serve it:

```bash
python -m http.server 5500
# then visit http://localhost:5500/index.html
```

`app.js` expects the API at `http://localhost:8000`. Change `API_BASE` at the top of `app.js` if you deploy elsewhere.

### Use it

1. Choose the product category.
2. Choose or capture a label photo.
3. Click **Scan & check compliance**.
4. Read the verdict badge, extracted fields and findings. Expand "Raw OCR output" for debugging.

---

## 12. Functional requirements: status matrix

| # | Requirement | Status | Notes |
|---|---|---|---|
| 1 | Image upload and product scanning | **Done** | `index.html`, `app.js`, `/api/scan` |
| 2 | Extraction of declarations and detection of mandatory declarations | **Partly done** | OCR and field extraction work. Detection of the *baseline* mandatory list needs the principal Rules text (Section 8.4) |
| 3 | Font size and readability analysis | **Started** | `box_height_px` captured. Conversion to millimetres needs a scale reference, and the font-size rule text is not yet in the dataset |
| 4 | Detection of missing, misleading or non-standard declarations | **Partly done** | Semantic missing-detection and forbidden-term checks exist. Only 2 label-checkable rules currently in the dataset |
| 5 | Compliance / non-compliance reports | **Partly done** | On-screen report done. Stored and printable reports not built |
| 6 | Attachment of photographs and supporting evidence | **Not built** | Needs storage layer |
| 7 | Repository of scanned products and inspection history | **Not built** | Needs database |
| 8 | Role-based access and secure authentication | **Not built** | Planned JWT and roles |
| 9 | Dashboard for monitoring compliance and enforcement | **Not built** | Depends on repository |
| 10 | Export to PDF and editable formats | **Not built** | Planned `reportlab` / `weasyprint` and `python-docx` |

---

## 13. Known limitations and honest caveats

1. **Only 2 of 11 rules are currently label-checkable.** The dataset is built from *amendments*. The baseline declarations that appear on most labels (MRP format, net quantity, date, consumer care, font size) live in the principal Rules 2011, which was not supplied. The pipeline is ready for them; the data is not.
2. **Embedding similarity is not legal reasoning.** It measures topical closeness. It can tell you a declaration *seems* present, but cannot judge subtle correctness (for example whether a unit price uses exactly the prescribed wording). That is why regex shape checks sit on top, and why uncertain cases are routed to manual review.
3. **The 0.42 threshold is a starting point.** It has not been tuned on real label photographs. Expect to adjust `SIMILARITY_THRESHOLD` in `semantic_engine.py` after testing.
4. **The "bonded warehouse proviso" rule is a coarse proxy** for "all mandatory declarations are present". Until the baseline checklist is in the dataset, its verdict reflects whether *some* label text resembles a declaration set, not a full completeness audit.
5. **Font size is not yet legally measurable.** Pixel height depends on camera distance. A reference object, a fixed capture protocol, or relative comparison is needed before the figure means anything.
6. **OCR quality bounds everything.** Curved packaging, glare, tiny print and low light reduce accuracy. Low-confidence text is currently still used; confidence weighting is a planned improvement.
7. **Verified with a stand-in model.** The control flow was run end to end in a sandbox that could not download the real embedding model, using a simple bag-of-words stub. The wiring is confirmed; real similarity scores must be sanity-checked on your machine.
8. **Category handling is minimal.** Selecting `imported` or `e-commerce_listing` currently behaves like `general`.
9. **The Rule 6(10A) interim-period reading** (Section 8.2) should be confirmed with a legal expert.
10. **Development-grade security.** CORS is open to all origins and there is no authentication. Do not expose this server publicly as is.
11. **Not legal advice.** Outputs are screening aids for officers, not adjudications.

---

## 14. Roadmap

Ordered so each phase depends only on what is already solid.

| Phase | Work | Depends on |
|---|---|---|
| **A. Complete the rule base** | Obtain G.S.R. 202(E), 784(E) and the GST-wording amendment. Encode baseline declarations, unit-price formats, forbidden tax terms and font-size rules | Source documents |
| **B. Tune the matcher** | Collect 30 to 50 real labels, tune the threshold, add per-rule match patterns, weight by OCR confidence | Phase A |
| **C. Font-size and readability** | Choose a scale method (reference card, fixed capture distance, or relative size), convert pixels to millimetres, apply the numeric rule | Phase A |
| **D. Report generation** | Structured report object, PDF export (`reportlab` / `weasyprint`), editable export (`python-docx`) | Phases A and B |
| **E. Repository** | Tables: `products`, `scans`, `findings`, `evidence_photos`, `inspections`. Search and retrieval | Phase D |
| **F. Authentication and roles** | JWT login; roles such as inspector, supervisor, admin; tighten CORS | Phase E |
| **G. Dashboard** | Compliance rate by category, violation trends, open vs. closed inspections | Phases E and F |
| **H. Hardening and deployment** | Tests, logging, configuration, containerization, technical documentation | All |

### Possible extensions
Barcode and QR reading; Hindi and regional-language OCR; an e-commerce listing checker for the country-of-origin filter rule; image quality feedback before scanning ("too blurry, retake"); multilingual embeddings.

---

## 15. Field research plan (citizen survey and live audit)

The problem is strongest when backed by evidence from real consumers.

### 15.1 Survey themes

| Section | Purpose | Example questions |
|---|---|---|
| **A. Habits** | Baseline behaviour | How often do you read labels before buying? Which declarations do you check? Where do you mostly shop? |
| **B. Experience** | Prevalence of non-compliance (core evidence) | Have you bought a product with missing, unclear or unreadable MRP, quantity or date? Imported goods without origin info? Ever paid above MRP? Which categories are worst? |
| **C. Awareness and complaints** | The enforcement gap | Do you know declarations are legally required? Do you know where to complain? Have you complained? If not, why? Trust in labelling (1 to 5) |
| **D. Solution fit** | Demand for the app | Would you use a free scanning app? Would it change your purchase? |
| **E. Demographics** | Segmentation | Age band, urban or rural, shopping channel |

### 15.2 Method

- Target 150 to 200 responses (state the real n even if smaller).
- Mix in-person intercept surveys (kirana stores, supermarkets, weekly markets) with a shared online form.
- Stratify across urban and rural, and online and offline shoppers.
- Under 10 minutes; mostly closed questions plus 2 to 3 open-ended ones for quotes.
- Collect with consent; anonymize before presenting.

### 15.3 Proving the findings in a presentation

1. A methodology slide: sample size, locations, dates, method.
2. Charts for headline percentages (for example share who encountered a labelling issue).
3. Two or three anonymized verbatim quotes.
4. Triangulation with public data. The National Consumer Helpline's monthly call volume rose more than tenfold between December 2015 (12,553) and December 2024 (155,138), and about 65% of grievances are now filed digitally. Weights-and-measures is a tracked complaint category. Cite the helpline's published reports directly.
5. **A live mini-audit with this tool:** photograph 15 to 20 real products, run them through the scanner, and report how many had at least one missing or non-compliant declaration. This is simultaneously field evidence of the problem and a demonstration of the solution.

---

## 16. Testing and verification performed

| Check | Result |
|---|---|
| Re-read all 8 supplied PDFs (text extraction for digital files; 150 DPI rasterization and visual reading for scanned files) | 7 distinct notifications confirmed; 1 duplicate; 1 mislabeled file identified |
| Rule JSON validity | Valid JSON, 11 rules, 9 gap items |
| Python syntax (`py_compile`) on `app.py`, `compliance_engine.py`, `semantic_engine.py` | Pass |
| JavaScript syntax (`node --check app.js`) | Pass |
| Rule filter | Confirms exactly 2 rules are label-checkable |
| End-to-end pipeline run with a stand-in embedding model | Category gate works (pan masala rule `not_applicable` for general, evaluated for pan masala); field extraction returns MRP, quantity, date, consumer care, origin |
| Date regex test | `05/2026`, `05/06/2026`, `May 2026`, `MAY-2026`, `DEC.2025` all matched |

**Not yet done:** tests with the real embedding model on real label photos; automated unit tests; load testing.

---

## 17. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| VS Code shows `Import "compliance_engine" could not be resolved` | Pylance cannot see the file. Ensure all project files share one folder, open the **folder** (File > Open Folder) rather than a single file, restart the language server, and check the selected interpreter. If `python app.py` runs without `ModuleNotFoundError`, the warning is cosmetic. |
| `ModuleNotFoundError: sentence_transformers` | `pip install sentence-transformers` in the same environment you run the server from |
| `Form data requires "python-multipart"` | `pip install python-multipart` |
| First start is slow | The embedding model is loading and rules are being encoded (warm-up). Later requests are fast. |
| Model download fails | Needs internet once to fetch public model weights; no account or key is required |
| Paddle crashes with oneDNN / PIR errors | Keep the four `os.environ[...] = "0"` lines at the **top** of `app.py`, before any Paddle import |
| Browser shows "Error connecting to backend" or CORS errors | Make sure the server is running on port 8000, and that `API_BASE` in `app.js` matches |
| "No text detected on the label" | Use a sharper, well-lit, straight-on photo |
| Everything reports "missing" | Similarity threshold may be too high for your labels; test and lower `SIMILARITY_THRESHOLD` carefully |
| Dot-matrix text unreadable | Adjust the erosion kernel size or iterations in `app.py` |

---

## 18. Glossary

| Term | Meaning |
|---|---|
| **Legal Metrology** | Law and practice governing weights, measures and packaged-commodity declarations |
| **Packaged commodity** | A product pre-packed in a fixed quantity for retail sale |
| **MRP** | Maximum Retail Price, inclusive of all taxes |
| **Mandatory declarations** | Information legally required on a pack: name and address, net quantity, MRP, date, consumer care, and so on |
| **G.S.R.** | General Statutory Rules: the numbering of a government notification in the Gazette of India |
| **AEO Tier-2 / Tier-3** | Authorised Economic Operators, certified by the Central Board of Indirect Taxes and Customs to speed customs clearance for compliant importers and exporters |
| **Bonded warehouse** | A customs-controlled warehouse where imported goods are held before duty payment or clearance |
| **OCR** | Optical Character Recognition: converting image pixels to text |
| **Embedding** | A numeric vector representing the meaning of a piece of text |
| **Cosine similarity** | A measure of how close two embeddings are in meaning (1 means identical direction, 0 unrelated) |
| **Deterministic check** | A rule that always gives the same answer for the same input (for example forbidden-term search) |
| **Dot-matrix print** | Text formed from separate dots; common for stamped batch and MRP details |
| **NCH** | National Consumer Helpline, run by the Department of Consumer Affairs |
| **RBAC** | Role-based access control |

---

## 19. Source documents and references

### Legal source documents supplied (Gazette of India, Extraordinary, Part II, Section 3(i))
- G.S.R. 318(E), 13 April 2011: Legal Metrology (Packaged Commodities) (Amendment) Rules, 2011
- G.S.R. 734(E), 30 September 2011: Second Amendment Rules, 2011
- G.S.R. 832(E), 23 November 2011: Corrigendum to the Third Amendment Rules, 2011
- G.S.R. 881(E), 2 December 2025: Second (Amendment) Rules, 2025
- G.S.R. 128(E), 13 February 2026: Amendment Rules, 2026
- G.S.R. 312(E), 27 April 2026: Second Amendment Rules, 2026
- G.S.R. 418(E), 29 May 2026: Third Amendment Rules, 2026

### Referenced but **not** supplied
- G.S.R. 202(E), 7 March 2011: the principal Legal Metrology (Packaged Commodities) Rules, 2011
- G.S.R. 784(E), 24 October 2011: Third Amendment Rules, 2011

### Public background
- Legal Metrology Act, 2009 (1 of 2010)
- National Consumer Helpline: consumerhelpline.gov.in (complaints, annual reports, Legal Metrology FAQ)
- Department of Consumer Affairs, Legal Metrology Division FAQs

### Libraries
FastAPI, Uvicorn, Pydantic, PaddleOCR and PaddlePaddle, OpenCV, NumPy, sentence-transformers (model `all-MiniLM-L6-v2`).

---

## Disclaimer

This software is a screening aid. Its findings are based on OCR of a photograph and on a rule dataset limited to the documents listed above. It does not replace inspection by a Legal Metrology officer or professional legal advice. Always verify against the official Gazette text.
