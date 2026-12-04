# GoVan local demo

Start everything from the repository root by double-clicking START_GOVAN.bat.
It starts or reuses a detached supervisor, waits for backend and frontend health,
checks both public-site CORS origins, and restores Android USB forwarding when an
authorized device is connected. Service logs are stored under
%LOCALAPPDATA%\GoVan\logs; email outbox data stays outside the repository.

Local URLs:

- Public marketing site: http://127.0.0.1:5500/
- Organization enrollment: http://127.0.0.1:5500/enroll.html
- API health: http://127.0.0.1:8000/health
- Organization Admin / Fleet Manager: http://127.0.0.1:5173/
- Parent PWA: http://127.0.0.1:5174/
- Super Admin: http://127.0.0.1:5175/

The active development database is backend/govan.db (SQLite). The launcher
reuses it and does not migrate or reset it. Organization applications require
contact email verification, Super Admin review and approval, then a provisioned
Organization Admin account with single-use activation. Store download links
remain marked unpublished until real store URLs are configured.
