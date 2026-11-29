# app/

The Team Leave Tracker application. It is intentionally empty at the start:
it is created by the AIDLC runs LT-001 … LT-006 (see `requirements/`).

## Database
The database (`leave.db`) is created automatically on first start. A database from an earlier version is
upgraded automatically on start (LT-006: the public holiday list, and working days stored on each request,
with older requests recounted once). No manual steps are needed.
