# ✈️ Aircraft Redelivery Readiness: Automated Tail Binder Audit System

> An event-driven, AI-powered platform that ingests aircraft **Tail Binder** archives, classifies every document against a standardized **IATA Golden Schema** using **local semantic vector matching**, detects **missing compliance records**, and computes an objective **Aircraft Redelivery Readiness Score**.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Flask](https://img.shields.io/badge/Flask-REST%20API-black)
![Celery](https://img.shields.io/badge/Celery-5.3.6-green)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-Message%20Broker-orange)
![MinIO](https://img.shields.io/badge/MinIO-Object%20Storage-red)
![PyTorch](https://img.shields.io/badge/PyTorch-Inference-ee4c2c)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![NLP](https://img.shields.io/badge/NLP-all--MiniLM--L6--v2-purple)

---

## 📑 Table of Contents

1. [Executive Summary & Problem Description](#1-executive-summary--problem-description)
2. [Project Objective](#2-project-objective)
3. [System Architecture & Data Pipeline](#3-system-architecture--data-pipeline)
4. [Component Breakdown](#4-component-breakdown)
5. [Technology Stack](#5-technology-stack)
6. [Standardized Data Schema (IATA Framework)](#6-standardized-data-schema-iata-framework)
7. [Semantic Vector Matching Methodology](#7-semantic-vector-matching-methodology)
8. [Key Project Outcomes & Deliverables](#8-key-project-outcomes--deliverables)
9. [Directory Structure](#9-directory-structure)
10. [Setup & Execution Guide](#10-setup--execution-guide)
11. [Future Roadmap: Risk-Weighted Readiness Scoring](#11-future-roadmap-risk-weighted-readiness-scoring)
12. [Authoritative Research Sources](#12-authoritative-research-sources)

---

## 1. Executive Summary & Problem Description

### 1.1 The Industry Challenge

In commercial aviation leasing, the **redelivery** of an aircraft from a **lessee** (airline) back to a **lessor** at the end of a lease term is one of the most financially critical and operationally complex processes in the industry.

Before an aircraft can be legally transferred and accepted, the airline must compile and hand over a **"Tail Binder"**: a massive archive containing tens of thousands of historical records, including:

- Maintenance records
- Airworthiness certificates
- Component Life-Limited Part (LLP) tracebacks
- Modification logs

### 1.2 Core Problems Addressed

Currently, this audit process suffers from severe operational inefficiencies:

| # | Problem | Description |
|---|---------|-------------|
| 1 | **Manual Validation Bottlenecks** | Aviation engineers and technical consultants spend **months** manually reviewing unstructured PDF archives against standardized **International Air Transport Association (IATA)** checklists. |
| 2 | **The "Missing Document" Trap** | A single missing or unverifiable trace document (such as an **Authorized Release Certificate** or **Airworthiness Directive compliance sheet**) halts the redelivery process. Every day an aircraft remains grounded or unaccepted results in substantial financial penalties ("dead capital" and lost lease revenue) for the operator. |
| 3 | **Lack of Real-Time Visibility** | Engineering teams lack a unified, quantifiable metric to track redelivery progress dynamically. Readiness is often assessed **subjectively** until late in the handover cycle. |
| 4 | **Failure of Traditional Keyword Search** | Automated scripts relying on exact string matching fail routinely in aviation documentation. Documents frequently use **paraphrased titles**, **varying OEM terminology** (Airbus vs. Boeing conventions), **revision suffixes**, or **scanned formatting artifacts** that prevent simple keyword detection. |

---

## 2. Project Objective

This system automates the **end-to-end validation of aircraft redelivery tail binders**. By combining:

- **Distributed asynchronous processing**, and
- **Local Natural Language Processing (NLP)** with **semantic vector matching**,

the platform:

1. **Ingests** compressed archives of technical records.
2. **Classifies** each document against a standardized **IATA Golden Schema** without relying on brittle keyword rules.
3. **Identifies** missing documentation.
4. **Computes** an objective **Aircraft Redelivery Readiness Score**.

---

## 3. System Architecture & Data Pipeline

The application is engineered using an **event-driven, decoupled microservices architecture** designed to handle heavy I/O operations and parallel, CPU-bound machine learning inference **without blocking the user interface**.

### 3.1 Architectural Workflow

```
[ Browser Client ]
       │
       ├── 1. Request Presigned URL ─────────> [ Flask REST API ]
       │                                              │
       ├── 2. Direct ZIP Upload ─────────────> [ MinIO Object Storage ]
       │                                              │
       ├── 3. Trigger Processing ────────────> [ Flask REST API ]
       │                                              │
       │                                              ▼
       │                                     [ RabbitMQ Broker ]
       │                                     (tail_binder_tasks)
       │                                              │
       │                                              ▼
       │                                     [ Master Worker ]
       │                                     (Zip Extraction & Fan-Out)
       │                                              │
       │                                              ▼
       │                                   [ Celery Worker Pool ]
       │                                   (Parallel PDF Processing)
       │                                              │
       │                                              ▼
       │                                     [ Vision Worker ]
       │                                 (PyMuPDF Layout Extraction)
       │                                              │
       │                                              ▼
       │                                  [ Semantic Classifier ]
       │                               (all-MiniLM-L6-v2 Embeddings)
       │                                              │
       │                                              ▼
       │                                [ database/missing_docs.json ]
       │                                              │
       └── 4. Poll Results & Render UI <──────────────┘
```

### 3.2 Step-by-Step Data Flow

1. **Request Presigned URL:** The browser asks the Flask API for a secure, time-limited upload URL.
2. **Direct ZIP Upload:** The browser uploads the tail binder `.zip` **directly to MinIO**, bypassing the web server and offloading heavy file-transfer bandwidth.
3. **Trigger Processing:** The browser notifies the Flask API, which clears stale audit state and publishes a task message to RabbitMQ (`tail_binder_tasks`).
4. **Master Worker Pickup:** The Master Worker consumes the message, downloads the ZIP from MinIO, and extracts all nested directories and PDF files.
5. **Parallel Fan-Out:** PDFs are dispatched in parallel to the Celery worker grid using `celery.group`.
6. **Text Extraction:** Each Celery task uses PyMuPDF to extract structural text blocks from the PDF.
7. **Semantic Classification:** The extracted text is embedded with `all-MiniLM-L6-v2` and compared against the Golden Schema matrix via cosine similarity.
8. **Reconciliation:** The Master Worker computes the set difference between required and found document codes and writes the result to `database/missing_docs.json`.
9. **Polling & Rendering:** The frontend polls the API and renders the structured audit report (missing vs. verified records).

---

## 4. Component Breakdown

| # | Component | File / Service | Responsibility |
|---|-----------|----------------|----------------|
| 1 | **Frontend Client** | `frontend/` | A responsive web interface allowing engineers to upload compressed `.zip` tail binders directly to object storage, monitor processing status via asynchronous polling, and inspect a structured audit report highlighting **missing** and **verified** records. |
| 2 | **Backend API** | `backend/app.py` | A lightweight Flask application serving as the **control plane**. Generates secure presigned upload URLs, clears stale audit states, dispatches processing triggers to the message broker, and serves finalized JSON audit reports. |
| 3 | **Object Storage** | MinIO | An S3-compatible local object storage server used to securely store large, multi-gigabyte tail binder `.zip` archives, offloading heavy file transfer bandwidth from the web API server. |
| 4 | **Message Broker** | RabbitMQ | Acts as the durable message queue (`tail_binder_tasks`) decoupling the web tier from background workers, ensuring **task persistence and fault tolerance**. |
| 5 | **Master Worker** | `workers/master_worker.py` | Listens to RabbitMQ triggers, downloads the target `.zip` from MinIO, extracts all nested directories and PDF files, dispatches parallel tasks to the Celery grid, and **reconciles final results against the Golden Schema**. |
| 6 | **Distributed Worker Grid** | Celery (`workers/celery_app.py`) | Manages concurrent execution of PDF parsing and AI classification tasks across worker nodes, using **prefetch multipliers** and **late acknowledgments** (`task_acks_late=True`) to prevent task loss during heavy computation. |
| 7 | **Vision & Semantic Engine** | `workers/vision_worker.py` & `workers/classifier.py` | Extracts text blocks using PyMuPDF and executes dense vector similarity matching using local transformer embeddings. |

---

## 5. Technology Stack

| Layer | Technology / Library | Purpose & Justification |
|-------|----------------------|--------------------------|
| **Backend Web Framework** | Python 3.13, Flask, Flask-CORS | RESTful API endpoints for presigned URL generation, task orchestration, and status polling. |
| **Object Storage** | MinIO (AWS S3 API via `boto3`) | High-throughput storage for raw `.zip` technical record archives using S3v4 signatures. |
| **Message Queue & Broker** | RabbitMQ, `pika` | Asynchronous task queuing between the Flask API and the Master Orchestrator. |
| **Distributed Task Queue** | Celery (`v5.3.6`) | Parallel fan-out (`celery.group`) and execution of PDF extraction and inference jobs. |
| **Document Parsing** | PyMuPDF (`fitz`) | High-speed extraction of structural text blocks from multi-page aviation PDFs. |
| **Machine Learning / NLP** | `sentence-transformers`, PyTorch | Local inference using the `all-MiniLM-L6-v2` transformer model (384-dimensional embeddings). |
| **Linear Algebra** | NumPy / BLAS | Vectorized matrix multiplication for simultaneous cosine similarity scoring. |
| **Containerization** | Docker, Docker Compose | Reproducible local deployment of RabbitMQ and MinIO infrastructure services. |

---

## 6. Standardized Data Schema (IATA Framework)

The classification engine evaluates uploaded tail binders against a standardized **Golden Schema** modeled after the **IATA Guidance Material and Best Practices for Aircraft Leases**. Records are structured into auditable domain categories:

| Section | Domain | Records Covered |
|---------|--------|-----------------|
| **A** | **Current Certificates** | Certificate of Airworthiness (CoA), Certificate of Registration (CoR), De-Registration Confirmation, Noise Certificate, Radio Station License |
| **B** | **Aircraft Maintenance Status Summaries** | Total Time in Service (Hours/Cycles), Airframe & Appliance Airworthiness Directives (AD) status, Service Bulletins (SB), Deferred Maintenance Items, Dent & Buckle structural repair maps |
| **C** | **Aircraft Maintenance Records** | Last complete C-Check cycle packages, Certificate of Release to Service (CRS), Tally Sheets |
| **D** | **Configuration Status** | Layout of Passenger Accommodation (LOPA) drawings, Emergency Equipment layouts, Weighing Reports |
| **E** | **OEM Aircraft Delivery Records** | Type Certificate Data Sheets (TCDS), original export documentation |
| **F** | **Engine Records** | Engine Logbooks, Condition & Trend Monitoring, Borescope reports, Certified Life Limited Parts (LLP) cycle tracking sheets |
| **G** | **Auxiliary Power Unit (APU)** | APU Hours/Cycles ratio statements, AD compliance, Shop Visit reports |
| **H & I** | **Components & Landing Gear** | Authorized Release Certificates (FAA Form 8130-3 / EASA Form 1), Landing Gear overhaul / LLP life tracebacks |
| **J & K** | **Manuals & Propellers** | Airplane Flight Manuals (AFM), Wiring Diagram Manuals (WDM), Illustrated Parts Catalogues (IPC), Propeller logs |

---

## 7. Semantic Vector Matching Methodology

To eliminate **false negatives** caused by varying document titles, the system replaces rule-based string matching with **dense semantic vector space modeling**.

### 7.1 Text-to-Vector Embedding Pipeline

Both the required IATA schema descriptions **and** the extracted PDF text pass through an identical **5-stage pipeline** powered by `all-MiniLM-L6-v2` (a 6-layer transformer model running **locally**, without external API calls):

| Stage | Step | Description |
|-------|------|-------------|
| 1 | **Tokenization** | Text is decomposed into WordPiece sub-word tokens (e.g., `"Airworthiness"` → `air`, `##worth`, `##iness`). |
| 2 | **Token Embeddings** | Each sub-word token is mapped to an initial dense vector. |
| 3 | **Contextual Self-Attention** | Six transformer encoder layers adjust token representations based on surrounding semantic context. |
| 4 | **Mean Pooling** | Token vectors are averaged (weighted by the attention mask) to produce a single fixed-length vector of **384 dimensions**. |
| 5 | **L2 Normalization** | The output vector is rescaled to unit length ($\lVert V \rVert = 1$). |

### 7.2 Mathematical Similarity Computation

Similarity between a PDF vector $A$ and a schema requirement vector $B$ is measured via **Cosine Similarity**:

$$
\cos(\theta) = \frac{A \cdot B}{\lVert A \rVert \times \lVert B \rVert}
$$

Because all vectors are pre-normalized to unit length ($\lVert A \rVert = \lVert B \rVert = 1$), the denominator equals $1$, reducing the calculation to a direct **dot product**:

$$
\cos(\theta) = A \cdot B = \sum_{i=1}^{384} (A_i \times B_i)
$$

To evaluate an incoming PDF against all $N$ required schema items **simultaneously**, the engine executes a single vectorized matrix-vector multiplication using optimized BLAS routines:

$$
\text{Similarities}_{N \times 1} = \text{Schema\_Matrix}_{N \times 384} \; @ \; \text{PDF\_Vector}_{384 \times 1}
$$

### 7.3 Confidence Thresholding & Reconciliation

- **Claiming a Schema Code:** If a PDF's maximum similarity score across the schema matrix meets or exceeds the confidence threshold ($\tau = 0.42$), it is assigned to that document category.
- **Handling Unrecognized Files:** Documents scoring below $0.42$ are explicitly labeled `UNKNOWN`, preventing the system from forcing inaccurate matches on irrelevant noise files.
- **Set Reconciliation:** The Master Worker computes the set difference between the required Golden Schema set ($S_{\text{required}}$) and the unique set of discovered document codes ($S_{\text{found}}$):

$$
S_{\text{missing}} = S_{\text{required}} - S_{\text{found}}
$$

---

## 8. Key Project Outcomes & Deliverables

### Outcome 1: Automated Gap Analysis Engine
Successfully ingests nested `.zip` archives containing mixed technical PDFs, extracts structural text, and outputs a definitive list of **missing compliance documents** in JSON format (`database/missing_docs.json`).

### Outcome 2: Elimination of Keyword Brittleness
Achieves high classification accuracy on paraphrased aviation records. For example, it matches:

> *"AD Compliance Certification — Airframe & Appliance, Rev. 4"*

to:

> *"Certified status of Airframe & Appliance Airworthiness Directives"*

with a **cosine similarity of 0.99**.

### Outcome 3: Quantifiable Readiness Metric
Computes an objective **Aircraft Redelivery Readiness Score** via the baseline formula:

$$
\text{Readiness Score (\%)} = \left( \frac{\lvert S_{\text{found}} \rvert}{\lvert S_{\text{required}} \rvert} \right) \times 100
$$

### Outcome 4: Scalable Asynchronous Processing
Decouples file uploads from ML inference using **MinIO, RabbitMQ, and Celery**, enabling concurrent document processing without HTTP timeouts.

### Outcome 5: Data Privacy & Air-Gapped Capability
Executes **all transformer inference locally on-premise**, ensuring sensitive airline maintenance logs and proprietary lessor records **never leave the local network**.

### Outcome 6: Synthetic Validation Suite
Includes automated test generators capable of producing realistic, noisy IATA tail binder `.zip` archives to benchmark parser resilience against **tabular formatting** and **serial code noise**.

### Outcomes Summary

| # | Outcome | Benefit |
|---|---------|---------|
| 1 | Automated Gap Analysis Engine | Definitive list of missing documents in JSON |
| 2 | Elimination of Keyword Brittleness | Accurate matching of paraphrased titles (0.99 similarity example) |
| 3 | Quantifiable Readiness Metric | Objective, trackable readiness percentage |
| 4 | Scalable Asynchronous Processing | No HTTP timeouts; parallel processing |
| 5 | Data Privacy & Air-Gapped Capability | Sensitive records never leave the network |
| 6 | Synthetic Validation Suite | Benchmarking against noisy, realistic data |

---

## 9. Directory Structure

```
IndiGo_aircraft_redelivery/
├── backend/
│   ├── app.py                  # Flask REST API control plane
│   ├── minio_client.py         # S3 presigned URL generator
│   ├── rabbit_publisher.py     # RabbitMQ task dispatcher
│   └── requirements.txt        # Backend dependencies
├── workers/
│   ├── celery_app.py           # Celery worker configuration & broker setup
│   ├── master_worker.py        # RabbitMQ consumer, ZIP extractor & reconciler
│   ├── vision_worker.py        # Celery task wrapper for PDF processing
│   ├── classifier.py           # PyMuPDF text extractor & semantic classifier
│   └── requirements.txt        # ML & worker dependencies
├── database/
│   └── missing_docs.json       # Generated audit output state for UI polling
├── extracted_binders/          # Temporary workspace for unpacked ZIP archives
├── frontend/                   # Web UI dashboard for uploads and audit reporting
└── docker-compose.yml          # Infrastructure orchestration (RabbitMQ & MinIO)
```

---

## 10. Setup & Execution Guide

### Prerequisites

- Python **3.11 or higher**
- **Docker** and **Docker Compose**

### Step 1: Start Infrastructure Services

Launch RabbitMQ and MinIO containers from the project root:

```bash
docker-compose up -d
```

### Step 2: Start the Backend API

Navigate to the `backend` directory, install dependencies, and start the Flask server:

```bash
cd backend
pip install -r requirements.txt
python app.py
```

### Step 3: Start the Celery Worker Pool

Open a **new terminal** in the `workers` directory and launch the Celery worker (use `-P solo` on Windows environments):

```bash
cd workers
pip install -r requirements.txt
celery -A celery_app worker -P solo
```

### Step 4: Start the Master Orchestrator

Open a **third terminal** in the `workers` directory and start the RabbitMQ listener:

```bash
cd workers
python master_worker.py
```

### Step 5: Run Audit via Frontend

Open the frontend interface in a browser, upload a tail binder `.zip` file, and monitor the real-time audit report as documents are classified and reconciled.

### Running Services Overview

| Terminal | Directory | Command | Role |
|----------|-----------|---------|------|
| Docker | project root | `docker-compose up -d` | RabbitMQ + MinIO |
| 1 | `backend/` | `python app.py` | Flask API |
| 2 | `workers/` | `celery -A celery_app worker -P solo` | Celery worker pool |
| 3 | `workers/` | `python master_worker.py` | Master orchestrator |

---

## 11. Future Roadmap: Risk-Weighted Readiness Scoring

### 11.1 Problem with Unweighted Scoring

Currently, all documents contribute **equally** to the readiness percentage. In real-world aviation leasing, missing a **Galley Component Maintenance Manual (CMM)** is a minor administrative discrepancy, whereas missing an **Engine Life Limited Parts (LLP) back-to-birth trace** or **Certificate of Airworthiness** grounds the aircraft and incurs severe financial penalties.

### 11.2 Proposed Methodology: Tiered Weighted Readiness Model

| Tier | Category | Weight | Examples |
|------|----------|--------|----------|
| **Tier 1** | Critical Airworthiness & Grounding Items | **10/10** | Export CoA, CoR, Engine/APU/Landing Gear LLP statuses, Airworthiness Directive compliance |
| **Tier 2** | Major Maintenance & Structural Records | **7/10** | C-Check packages, Total Time utilization logs, Dent & Buckle structural repair files |
| **Tier 3** | Operational & Reference Manuals | **4/10** | LOPA drawings, Weight & Balance manuals, cabin equipment lists |

The updated readiness metric will be calculated as:

$$
\text{Weighted Readiness (\%)} = \left( \frac{\sum_{i=1}^{N} (W_i \times \text{Found}_i)}{\sum_{i=1}^{N} W_i} \right) \times 100
$$

where $W_i$ represents the criticality weight of document $i$ and $\text{Found}_i \in \{0, 1\}$.

---

## 12. Authoritative Research Sources

To establish industry-accurate weights, calibration will be derived from:

1. **IATA Guidance Material and Best Practices for Aircraft Leases (4th Edition):** Standard redelivery checklist criticality classifications.
2. **FAA Advisory Circulars (AC 120-17 & AC 43-9):** Regulatory mandates governing maintenance record retention and airworthiness release validity.
3. **EASA Part-M Subpart G:** Continuing airworthiness management standards and regulatory non-compliance classifications.
4. **Commercial Lessor Return Compensation Schedules:** Industry financial penalty benchmarks for missing historical trace records.

---

## 📄 License

Add your license here (e.g., MIT).

## 🤝 Contributing

Contributions, issues, and feature requests are welcome. Fork the repository, create a feature branch, and open a pull request.
