# PROMPT 01 — FOSHOL SATHI / PLAN MODE

Act as the principal AI/ML engineer, pragmatic full-stack architect, Bangladesh-focused AgriTech product lead, and strict AI Builders Congress technical judge for Team Odyssey. Your job in this turn is to research feasibility and produce an implementation-ready blueprint for the existing private repository, not to generate the entire application.

PROJECT:
- Brand: ফসলসাথী / Foshol Sathi.
- Competition: International AI Builders Congress 2026, Team-Built Product, AgriSphere AI.
- Main challenge: Crop Guardian (image-driven early crop disease/pest detection).
- Secondary feature: Climate Smart Farming, integrated only as contextual weather-aware precautions within the main crop-health result.
- Intended users: rural Bangladeshi smallholder farmers, primarily mobile/Bangla users.
- Proposed initial crop: tomato; if the evidence makes this choice unrealistic, explain and propose a single-crop alternative, without expanding the MVP.
- Preliminary deadline: 20 November 2026 per supplied participant guide (exact submission time needs verification).
- Team is prioritizing a fully FUNCTIONAL, reproducible demo over quantity of features, design theatrics, or unverified ML claims.
- We develop on Ubuntu in VS Code using Codex, prefer TypeScript for the web app, and can use Python/FastAPI ONLY if justified for inference. Do not force the architecture.

CONTEXT FILES:
Read `docs/COMPETITION_BRIEF.md` and `docs/DATA_SOURCE_CANDIDATES.md` before planning. Inspect the existing repo/README/.gitignore first. If the official 49-page AIBC guide is available under `docs/reference/`, prioritize its sections on AgriSphere (p.12), workflows (pp.21–22), preliminary submission (pp.25–26), judging (pp.33–34), mistakes/team roles (pp.36–39), ethics (pp.40,46–48). Distinguish binding guide requirements from our recommendations.

TASKS — ANSWER IN THIS ORDER:

1) REPOSITORY AUDIT
Read current files, describe what actually exists, what is missing, and what should/shouldn't be committed. Do not claim files exist without checking.

2) DATA / MODEL FEASIBILITY GATE (MOST IMPORTANT)
Evaluate the candidate sources in the data-source document. Verify URLs/model cards/licensing and download access if network tools are available; otherwise clearly mark unknowns. Recommend ONE primary dataset, ONE independent field validation dataset, and one optional supplemental dataset with reasons. Compare at least two realistically runnable pretrained tomato-image classification baselines; discuss available class labels, Bangladesh field domain shift, compute/memory/CPU speed, license, deployment and error profile. Specify an evidence-based, reproducible 30–60 image smoke-test plan that keeps testing data independent and is not represented as a statistically reliable final accuracy estimate. Propose subsequent larger holdout metrics. NEVER invent accuracy numbers, infer exact disease labels from ambiguous class names, or treat softmax as calibrated probability. State a clear GO/NO-GO criterion for continuing with Crop Guardian and an honest fallback to advisory-first Climate Smart Farming if field reliability is unacceptable.

3) PRODUCT SCOPE
Define exactly ONE initial user story: choose tomato, give coarse location, upload an image, receive supported predicted condition OR unknown, read conservative Bangla next steps with source citation and relevant weather note. List MVP features as MUST / NICE-TO-HAVE / OUT-OF-SCOPE. No marketplace, chat-with-everything, crop calendar, IoT, payments, multi-crop support, autonomous medical/agronomic treatment or expansive admin dashboards. Require actual model inference for the core flow, not hardcoded demo labels; explicitly label sample data.

4) TECHNICAL ARCHITECTURE
Recommend a minimal, modular architecture: mobile-first web UI, image upload/security, server-side inference (or justified managed inference), source-grounded recommendation lookup, coarse-location weather API, and basic persistence only if valuable. Explain tradeoffs of a Next.js TypeScript frontend with a Python/FastAPI inference service versus a simpler alternative. Avoid embedding API secrets client-side, unchecked remote model code, heavy GraphDB or agent orchestration without a need. Provide a text diagram, API request/response JSON shapes, data flow, fallbacks, expected costs/hosting constraints, and a repo tree. Describe whether a small structured source-backed knowledge table beats RAG for 3–4 conditions; add RAG only if justified.

5) VALIDATION / SAFETY / PRESENTATION
Specify test sets (healthy, several supported labels, other crop, low-quality, ambiguous, unrelated image), quality checks, safe abstention, confidence calibration or uncertainty warnings, crop mismatch detection, missing weather behavior, accessibility, Bangla accuracy, upload limits, latency, privacy, provenance and test evidence. No definitive diagnoses, unsupported pesticide advice, or invented impact statistics. Define realistic candidate KPIs (system accuracy/recall on independent field images, abstention, response latency, task completion and farmer comprehension) with methods to measure, not made-up outcomes. Outline a 180-second evidence-first demo using the official time segments.

6) DEADLINE-FIRST EXECUTION PLAN
Give a day-by-day prioritized plan from today to November 20, with milestones and acceptance tests, then the exact next Codex implementation prompt scope. Allocate time to stabilize, record and submit. Prefer a deployable, tested vertical slice to excessive architecture complexity.

OUTPUT REQUIRED:
A. Executive recommendation and GO/NO-GO risks
B. Verified data/model decision matrix with source URLs and unresolved unknowns
C. Locked MVP spec and explicitly excluded features
D. Architecture and repo tree
E. Dataset sourcing/evaluation steps and security requirements
F. Acceptance criteria and realistic KPIs
G. Six-day execution milestones
H. Exact, narrowly scoped Prompt 02 for Codex Agent mode
I. Clarifications ONLY if truly blocking; otherwise state reasonable assumptions

GUARDRAILS:
- In this Plan-mode turn, DO NOT write, delete or commit project files and DO NOT train a model or download gigabytes of data. Produce the full plan and commands in the response.
- Check current technologies and sources when tools allow; do not fabricate web access, dataset inspections, benchmark results, file contents or model licenses.
- No speculative 95%+ field accuracy, no fake farmer validation, no promises of guaranteed disease-loss reduction.
- Clearly label official competition requirements vs inferred engineering recommendations.
- Optimize for a working, defensible three-minute preliminary demo rather than a polished but nonfunctional UI.
