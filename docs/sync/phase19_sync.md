# NotebookLM / Obsidian Sync: Phase 19 Ingestion, Standardization & Taxonomy
**Topic:** Mass Metadata Ingestion, Standardization, and Taxonomy Classification
**Active State:** Phase 19 Standardized Pipeline Complete
**Date:** August 2026

## 1. Context & Objectives
BrickGenius previously ingested OMR (Official Model Repository) files under raw, messy names (e.g. `10001 Metro Liner.ldr`, `10002-1.mpd`). This update integrates Rebrickable daily taxonomy dumps, renames all physical and database entries into a clean structured format, classifies sets semantically from broad to specific categories, structures build styles, and implements a modern UI query filter.

## 2. Ingestion & Pre-Caching Architecture
1. **Direct GZIP Streaming:** Daily Rebrickable dumps (`sets.csv.gz`, `themes.csv.gz`, `parts.csv.gz`, `part_categories.csv.gz`, `inventories.csv.gz`) are downloaded and parsed entirely in-memory using Python's `urllib`, `gzip`, and `csv` modules.
2. **RAM-Based Metadata Cache:** To avoid performing thousands of database queries during directory scanning walks, `sets` and `themes` are pre-cached in memory:
   - Sets: `sets_cache = {set_num: {"name": name, "year": year, "theme_id": theme_id}}`
   - Themes: `themes_cache = {id: {"name": name, "parent_id": parent_id}}`
3. **Idempotency & Manifest:** SHA-256 hashes of standard files are compared against the `Ingestion_Manifest` table to skip duplicate ingestion.

## 3. Name Standardization Convention
Raw model names are standardized cross-platform to:
```
#<SetID> <Official Clean Name> (<Year>) ; <Theme> - <Subtheme>
```
*Example:* `#10001 Metroliner (2001) ; Train - 9V.mpd`

## 4. Semantic Taxonomy Schema
The database table `Model_Taxonomy` contains the following structural columns:
* `broad_category`: Machine, Creature, Structure, Other
* `medium_category`: Land Vehicle, Aircraft, Spacecraft, Building, Figure, Other
* `specific_category`: Car, Train, Airplane, Helicopter, Space Shuttle, Castle, Character, Creature, Other
* `build_style`: System, Technic, BrickHeadz, UCS, Microscale, Minifig-scale
* `custom_tags`: `snot_heavy`, `snot_moderate`, `modular_street`, `display_stand`, `architectural`, etc.
* `complexity_score`: Calculated logarithmically on part counts, SNOT ratios, and modern era bonuses (post-1996 sets).

## 5. API & UI Enhancements
* **Filtered Dropdown Query:** `/api/models?recent_only=true` filters database sets to post-1996 years (last 30 years). If empty (e.g. during active ingestion runs), it falls back gracefully to returning all models.
* **Path Resolution Fallback:** Clicks on standardized names in the client UI resolve dynamic disk paths by checking `Ingestion_Manifest` first before falling back to `resolve_ldraw_path`.
* **New Metadata Endpoint:** `/api/models/{model_name}/taxonomy` serves structured metadata, build styles, and complexity scores.
* **Modern UI Control:** A checkbox toggles `recent_only` directly inside the left panel overlay of `index.html`.
