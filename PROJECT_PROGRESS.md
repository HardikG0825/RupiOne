# RupiOne - Project Progress Tracker

## Module Status

| Module | Status | Tests | Remaining work |
|---|---|---|---|
| Frontend | COMPLETE | End-to-end UI workflows ready to verify | Capture updated screenshots in Phase 6 |
| Authentication | COMPLETE | Pending `test_db.py` alignment (Phase 5) | Verify in Phase 5 unit tests |
| Database | COMPLETE | Pending `test_db.py` alignment (Phase 5) | Phase 5: Align `tests/test_db.py` to `sqlite3` |
| Expense CRUD | COMPLETE | NEEDS TESTING | Verify in Phase 5 unit tests |
| CSV Import | COMPLETE | NEEDS TESTING | Verify `test_importer.py` in Phase 5 |
| Analytics | COMPLETE | NEEDS TESTING | Verify `test_analytics.py` in Phase 5 |
| Shared Expenses | COMPLETE | NEEDS TESTING | Verify `test_splitter.py` + `delete_shared` in Phase 5 |
| Export | COMPLETE | NEEDS TESTING | Verify in Phase 5 |
| Integration | COMPLETE | Manual 9-workflow verification in progress | Run Phase 5 full test suite |
| Documentation | BROKEN | N/A | Phase 6: Update `README.md`, `requirements.txt`, `screenshots/` |

## Known Bugs
1. `tests/test_db.py`: Still references `db.get_engine()` and `db.sa` — will be aligned to `sqlite3` and expanded in Phase 5.
2. `README.md`: Outdated documentation — scheduled for Phase 6.

## Fixed Bugs
- Phase 1–4 (`apps/app.py`): Connected all 9 screens to `db.py`, `importer.py`, `analytics.py`, `splitter.py`, and `seed_demo.py`; eliminated mock data, fixed `import_csv(uploaded, user=user)`, fixed `"OK"`/`"OVERSPEND"` status mapping, fixed `"sqlite"` storage label, added one-click demo seeding for logged-in users, added shared expense deletion, and enforced `plt.close()` cleanup.
- Phase 2 (`importer.py`, `analytics.py`, `splitter.py`, `seed_demo.py`, `sample_data/statement.csv`): Repaired backend modules, fixed `n=["Other"]`, removed import-time prints in `splitter.py`, added dynamic demo seeding, and created sample CSV.
- Phase 3 (`db.py`): Added automatic SQLite backup (`backup_db`), safe migrations (`init_db`), per-user `UNIQUE` constraints, `"local"` scoping for `user=None`, `pbkdf2_sha256$` hashing, `MAX_ATTEMPTS` lockout, `update_shared`/`delete_shared`, `get_user_settings`/`update_user_settings`, and `clear_all` row count return.

## Pending Tasks
- [ ] **Phase 4 Check:** Run `streamlit run apps/app.py` and verify the 9 workflows.
- [ ] **Phase 5:** Repair `tests/test_db.py`, expand test coverage across all modules, run `python -m unittest discover tests -v`, save `test_results.txt`.
- [ ] **Phase 6:** Complete `README.md`, `requirements.txt`, `screenshots/`, and final `PROJECT_PROGRESS.md`.

## Files Modified
- `apps/app.py`
- `db.py`
- `importer.py`
- `analytics.py`
- `splitter.py`
- `seed_demo.py`
- `sample_data/statement.csv` (new)
- `PROJECT_PROGRESS.md` (new)
