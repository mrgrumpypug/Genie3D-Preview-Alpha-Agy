# BrickGenius Sync Snippet - LDraw Library & Instruction DAG Scraper

- **Date:** 2026-08-13
- **Active Module:** [LEGO_Builder_DAG_Scraper.py](file:///c:/BrickGenius/scripts/LEGO_Builder_DAG_Scraper.py) and [LDraw_Parser_and_Connectivity_Logic.py](file:///c:/BrickGenius/scripts/LDraw_Parser_and_Connectivity_Logic.py)
- **Status:** Installed and flattened the official LDraw library. Upgraded the parser to recursively resolve studs/anti-studs through Type 1 sub-file paths (validated against part `3001` which has 8 studs). Deployed the instruction scraper to compile step-by-step brick placement DAGs and flag SNOT configurations via Y-axis vector deviations.
- **Compute Rules Met:** Instruction parsing, step transformations, and SNOT classification execute purely on CPU via NumPy.
