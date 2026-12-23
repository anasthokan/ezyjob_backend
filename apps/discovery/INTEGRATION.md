# Job Discovery inside ezyjob_backend

Job Discovery now runs in this Django process. The original FastAPI contracts stay on `/api/...`. The existing EzyJob REST API stays on `/api/v1/...`.

## Run

```bash
cd ezyjob_backend
.\.venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver 8000
```

Health: `GET /api/health`

Listings: `GET /api/jobs?state=All&platform=All&days=30&limit=20&page=1`

Django jobs API is unchanged: `GET /api/v1/jobs/`

## Database

Discovery reads MySQL through `MYSQL_*`. If those keys are empty, it uses Django `DB_*`.

Hourly listing sync still copies from `SOURCE_MYSQL_*` (`ezyjob_job_scrap`) into `ezyjob.jobs`.

Manual sync:

```bash
python manage.py sync_discovery_jobs
```

## Original docs

See `docs/discovery/` and `postman/discovery/`.
