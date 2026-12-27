# Retention & Hold Disposition Workbench

**AI-assisted independent synthetic technical demonstration.** No actual data, legal instructions, deletion action, assurance, or license grant. Durations and workflow are fictional policy assumptions, not legal requirements.

A date-expiry report may identify records whose scheduled retention has elapsed, but an investigation hold or required evidence dependency can supersede ordinary disposition eligibility. This lab implements a conservative, read-only disposition review queue, with explainable preservation reasons, a dependency witness path, future snapshots and CSV evidence.

## Run locally

Python 3.12 recommended. Installation may require dependency downloads; the application itself runs offline without keys.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8018. Explore the baseline snapshot 27 December 2026; choose a later planning date within 365 days. Filter queue by category or status, inspect a preservation witness path, and export the filtered review CSV. No records are deleted, no external system is connected and no form accepts private data.

```bash
python lifecycle.py
python -m unittest -v test_lifecycle
node --check ui.js
```

## Policy reasoning

The fixed synthetic frame includes 720 records and 70 simulated hold history entries, category-specific example retention periods, accountable owners (some missing), copy flags, logical sizes and evidence dependencies. An edge A→B means A requires B to remain available; it is not merely a data lineage relationship.

- Baseline preservation roots are any issued and unreleased direct hold (issue date ≤ snapshot, release date absent or > snapshot), unknown retention, retention not elapsed, missing owner, or a record not yet created. Expiry equal to the snapshot is elapsed under this illustrative convention. Explicit dates are calendar dates; no implied real time-zone/legal calculation.
- For each root, traverse required-source edges using breadth-first search and a visited set until no more records are reachable. Any required record is preserved even if its own date elapsed. The returned evidence path is the first discovered path under stable root order; it does not enumerate every root or shortest path globally. Cycles cannot loop indefinitely. A cycle without a preservation root may contain multiple review candidates; real disposition would require coordinated review and graph closure.
- Fail closed on incomplete dependency endpoints, duplicate IDs or unknown hold targets. A missing owner or expiry does not become an implicit release. Preservation reasons may overlap.
- A record without a preservation reason is a **REVIEW_CANDIDATE**, not a permission to delete. The fixture tracks primary plus simulated backup copies and logical MB only; storage is not modeled on a physical tier or deduplicated object basis. Backup deletion, selective restoration and actual copy verification remain separate concerns.

```text
synthetic record frame + hold history + as-of date
  -> direct preservation roots
  -> transitive required-source traversal
  -> preserve / review candidate + path and reasons
  -> FastAPI summary / queue / details / CSV
```

## Reproducible benchmark

Fixed fixture seed 2718. Baseline has 720 fictional records, 53 active directly held records, 61 with unknown expiry, 31 with missing owners, and 140 records with a dependency witness path. Reasons overlap.

| Policy comparison at 2026-12-27 | Candidate count | Candidates conflicting with full implemented policy | Logical MB of conflicting candidates |
|---|---:|---:|---:|
| Expiry date only | 480 | 148 | 36,184 |
| Date + direct active hold | 442 | 110 | 27,689 |
| Full illustrative policy | 332 | 0 | 0 |

Date-only marks 148 of 480 (30.83%) as candidates despite at least one of our fictional preservation conditions. Even after checking direct holds, 110 of 442 candidates conflict with the full policy. The full policy has 332 review candidates, 125 of which have a simulated backup copy. At a 180-day projection (2027-06-25) there are 399 candidates and 149 with a backup flag, under the same frozen inventory and hold history. This planning scenario assumes no additional holds, record changes or policy changes, not a forecast.

The zero conflict count for the full policy is by construction (the comparator uses those rules as reference), not independent proof, accuracy or regulatory compliance. None of the logical MB figures represent realizable savings or actually destroyed content. A professional implementation would validate the policy independently against adjudicated records, reconcile replica inventory, test exceptions and search all paths for decision accountability.

## API

- GET /api/summary?as_of=2026-12-27 → counts and policy-comparison totals.
- GET /api/records?status=PRESERVE&category=Invoice%20evidence&offset=0&limit=24 → paginated review.
- GET /api/records/R-0001?as_of=2026-12-27 → reasons, one dependency path and direct hold history.
- GET /api/export?status=REVIEW_CANDIDATE → filtered CSV.
- GET /api/benchmark → fixed baseline and 180-day evaluation.

FastAPI validates status, date and pagination; missing IDs return 404. There are no mutation or delete endpoints. Browser-only views show fictional records and locally served assets.

## Readiness limits

Production requires valid jurisdiction- and category-specific policy, documented authority and exception resolution, independently verified issue/release records and version history, real ownership and scope, verified downstream dependencies, inventory completeness, backup and replica controls, approval, segregation of duties, independently logged decisions and a tested restoration/hold process. Legal or compliance counsel should determine applicable policy; this repository does not do so. No private data, legal advice, package endorsements or commercial license grant.

**Verification:** 19 automated unit/API/integration tests passed, including unknown metadata, hold effective dates and releases, transitive requirements, cycles and incomplete graph rejection, preservation invariants, deterministic benchmark, API validation and CSV. JS syntax and static assets/API serving checked; independent interactive browser rendering not verified. Original demo code is public for inspection; dependency licenses remain separate and commercial reuse requires permission.
