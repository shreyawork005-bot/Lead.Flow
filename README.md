# LeadFlow — Lead Management MVP

LeadFlow helps a business collect and organise customer enquiries. This build includes:

- Separate business workspaces with account registration and login
- Password hashing and session-based authentication
- CSRF protection on form submissions
- Lead creation, editing, deletion, search and status filtering
- Follow-up dates and due/upcoming follow-up views
- Dashboard metrics and conversion analytics
- Shareable public enquiry form for each business
- CSV export and a health-check endpoint
- SQLite for local development; Gunicorn entry point for hosting

## Run locally on macOS

1. Extract the ZIP and open this folder in Terminal or VS Code.
2. Install dependencies:

   ```bash
   python3 -m pip install -r requirements.txt
   ```

3. Run the automated tests:

   ```bash
   python3 -m unittest -v
   ```

4. Start the app:

   ```bash
   python3 app.py
   ```

5. Open <http://127.0.0.1:5000>.

Keep the terminal open while using the app. Press Control+C to stop it.

## Environment configuration

`.env.example` documents the supported settings. For local use, copy it to `.env` and set a unique `SECRET_KEY`. The app generates a temporary secret if none is supplied, which means sessions will be invalidated after a restart.

Never share or commit `.env`, database files, passwords, or secret keys.

## Hosting entry point

The included `Procfile` starts Gunicorn. A hosting provider must supply a `PORT` environment variable and persistent storage for the SQLite database path. Set:

- `FLASK_ENV=production`
- `SECRET_KEY` to a long, random, private value
- `COOKIE_SECURE=1` when HTTPS is enabled
- `DATABASE_PATH` to a location on persistent storage

The app currently uses SQLite. Do not deploy it to an ephemeral filesystem if customer data must persist. For a multi-instance commercial service, migrate to managed PostgreSQL before launch.

## Important launch limitations

This is a working MVP, not a fully production-hardened SaaS. Before accepting real customer data, add and verify rate limiting/anti-spam controls, email verification and password recovery, database backups and restore testing, monitoring, privacy/terms documentation, data deletion/export procedures, and an independent security review. Confirm your hosting provider's persistent-volume and HTTPS configuration. Automated tests cover core application flows, not every production/security scenario.
