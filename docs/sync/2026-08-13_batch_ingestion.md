# BrickGenius Sync Snippet - Batch LDR Instruction Ingestion Pipeline

- **Date:** 2026-08-13
- **Active Module:** [batch_ingest_ldr.py](file:///c:/BrickGenius/scripts/batch_ingest_ldr.py)
- **Status:** Integrated batch loader script to automatically read and parse all `.ldr` files inside the datasets folder. Verified by importing a synthetic mock vehicle model, successfully saving standard and SNOT-flagged step mappings inside the SQLite database.
- **Compute Rules Met:** Ingestion script runs row-by-row on CPU memory to ensure zero VRAM impact.
