# Downloadable Exam Packs

Store optional modular study packs (2–5 MB max per file, `.json` or `.json.gz`) in this folder and register each one in the `packs` array of `../notices.json`.

Required manifest entry fields:
```json
{
  "id": "psc_current_affairs_2083_v1",
  "examType": "psc",
  "version": 1,
  "path": "packs/psc_current_affairs_2083_v1.json.gz",
  "sha256": "<lowercase sha256 hex>",
  "sizeBytes": 123456
}
```

CI (`scripts/validate.py`) verifies the file exists, matches `sha256`, and matches `sizeBytes` before deploying.

*Copyright reminder: only host original content you own or have permission to redistribute.*
