# Staff authentication setup

## What Phase 2 adds

- Individual staff accounts with `admin` and `agent` roles.
- Salted scrypt password hashes (plaintext passwords are never stored).
- A one-time first-administrator bootstrap from environment variables or Streamlit Secrets.
- Mandatory password change after bootstrap and after an admin creates an agent.
- Admin-only agent creation, activation/deactivation, and ticket assignment.
- Server-side ticket access checks: admins can access all tickets; agents can access only tickets assigned to their account.

## Local setup

1. Open `.env` (do not commit it).
2. Set the following values with a unique email, name, and temporary password of at least 12 characters:

   ```env
   STAFF_BOOTSTRAP_EMAIL=admin@example.com
   STAFF_BOOTSTRAP_NAME=TechStore Administrator
   STAFF_BOOTSTRAP_PASSWORD=use-a-unique-temporary-passphrase
   ```

3. Run `streamlit run admin.py`.
4. Sign in using the configured email and temporary password.
5. Set a new password when prompted.
6. Remove the three `STAFF_BOOTSTRAP_*` values from `.env` after the first admin has been created. The database account remains active.

The bootstrap runs only while the staff table is empty. Once any staff account exists, the bootstrap settings are ignored.

## Streamlit Community Cloud

Add the same three `STAFF_BOOTSTRAP_*` keys to App Settings > Secrets, along with `DATABASE_URL` and the Gemini settings. Launch the admin app, complete the first sign-in and password change, then remove the bootstrap keys from Secrets and restart the app.

Do not put real credentials in `.env.example` or `.streamlit/secrets.toml.example`.

## Staff workflow

- An admin creates support-agent accounts from the Staff management tab.
- The dashboard displays a generated temporary password once in the admin session. Deliver it to the agent using a secure channel; do not commit it or put it in a ticket.
- The agent signs in with their email and temporary password, then chooses a new password.
- Agents see only tickets assigned to their account. An administrator assigns or reassigns tickets from the ticket workspace.
- Deactivating an agent blocks future sign-ins and ticket access. Existing tickets remain in the database and can be reassigned by an admin.

## Security notes and limitations

- Passwords use Python's standard-library scrypt KDF with a unique random salt.
- Every privileged ticket query reloads the staff role and active status from the database. Hiding UI controls is not the authorization boundary.
- Customer conversations remain admin-only in this release because conversations are not yet linked to ticket records for per-ticket authorization.
- This phase does not yet add MFA, persistent login cookies, or database-backed login throttling. Add rate limiting and operational monitoring before exposing the dashboard to a broad public audience.
- The Streamlit app must be served over HTTPS in deployment. Keep the bootstrap values and `DATABASE_URL` out of source control.
