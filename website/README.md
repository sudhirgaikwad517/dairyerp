# akashdairyfarm.in

Public B2B website with its own admin panel at `/admin`. Nothing is shared with the ERP: own container, own SQLite
database (`data/website.db`), own login.

- **Text, products, photos, guides, phone numbers, FSSAI number, Google codes:** change in `/admin`.
  `app/content.py` is only the first content; it is not read again once the database exists.
- **Admin login:** `python create_admin.py` (server: `docker exec -it akashweb python create_admin.py`). Also resets a password.
- **Run on a PC:** `pip install -r requirements.txt`, then
  `WEBSITE_URL=http://127.0.0.1:8010 python -m uvicorn app.main:app --port 8010`

## Server

First time:

1. DNS: A records of `@` and `www` to the VPS.
2. `cd /opt/dairyerp/website && mkdir -p data && chown 1000:1000 data && docker compose up -d --build`
3. Copy `nginx-website.conf` to `/etc/nginx/sites-available/akashdairyfarm-website`, link it in `sites-enabled`, `nginx -t`, reload.
4. `certbot --nginx -d akashdairyfarm.in -d www.akashdairyfarm.in`
5. Create the admin login.

Update: `sh /opt/dairyerp/website/update.sh`. Backups: `backup.sh` runs every night (cron), into
`/opt/dairyerp/backups/website_*.tar.gz`. In a backup the database is `data/backup.db`; rename it to `website.db` to restore.
