# Trinixan Sports

A Streamlit storefront and product admin for Trinixan Sports in Kampala. Customers browse products and open a pre-filled WhatsApp order. Admins sign in to add, edit, remove, and upload product images.

## Free deployment design

- **App:** Streamlit Community Cloud, deployed from GitHub.
- **Database and images:** Supabase Postgres and Storage.
- **Cost:** Both have free tiers. No PHP host or paid compute is required.

Free services have limits: Streamlit apps sleep after 12 hours without traffic and do not guarantee persistence for files written to their local filesystem. Supabase Free includes 500 MB of database space and 1 GB of file storage; projects with very little database activity can pause after a week. The app stores its catalogue and images in Supabase, not on the Streamlit disk. These plans work for a small shop launch, but a busy shop may outgrow them.

## Set up Supabase

1. Create a Supabase project on the Free plan.
2. Open **SQL Editor**, paste and run `sql/supabase_setup.sql`. This creates the product table, locks direct anonymous table access, creates the public product-image bucket, and adds five example products.
3. Copy the project URL and create a Supabase **secret API key** from Project Settings → API Keys. Use it only on the server; never commit it or show it to customers. The app also supports the legacy service_role JWT during migration.
4. Copy the project's **publishable key** (or legacy anon key) from the same API Keys page. This is the public key used by Supabase Auth for customer email/password registration and sign-in; it is safe to use as the client-facing API key, but keep the secret key private.

## Configure the admin

Generate a password hash from a terminal:

```sh
python3 scripts/hash_password.py
```

Choose a unique admin password of at least 12 characters. Copy the output hash. The script only prints the salted PBKDF2 hash, not the password.

Create `.streamlit/secrets.toml` based on `.streamlit/secrets.toml.example` and set:

- `supabase.url`, `supabase.secret_key`, and `supabase.publishable_key`
- `admin.username` and `admin.password_hash`
- `store.whatsapp_number` in international digits-only format, e.g. `256743923076`

The local secrets file is ignored by Git. Product images are checked as actual JPG/PNG/WebP files, limited to 5 MB, and stored in the Supabase bucket.

## Customer email/password accounts

The Account page offers separate sign-in and account creation forms using Supabase Auth. New registrations use email verification when that option is enabled in Supabase. If a customer cannot access an account, the page directs them to contact the store for help; an automatic password-reset flow is not included yet. Guest browsing, Google sign-in, the cart and WhatsApp checkout remain available. Customer sessions are kept in the current Streamlit session and do not grant administrator permissions.

In Supabase Dashboard → Authentication → URL Configuration, set the Site URL to the storefront domain and add the storefront domain to the Redirect URLs. In Authentication → Providers → Email, enable email signups and email confirmations according to the store's policy. The Streamlit app's Account page uses the Supabase publishable/anon key; it never exposes the server-side secret key.

## Google customer and administrator sign-in

The storefront supports optional Google sign-in through Streamlit OpenID Connect. Guest browsing and WhatsApp checkout remain available. A signed-in customer is not granted admin permissions. The only Google administrator is the verified account trinixanstallion@gmail.com; the app checks Google's email_verified claim and an exact email match. The existing password-based admin login remains available as a fallback.

To enable Google sign-in:

1. In Google Cloud Console, configure the Google Auth Platform OAuth consent screen for external users and add any test users while the app is in testing.
2. Create an OAuth 2.0 Web application client. Add https://trinixan-sports.streamlit.app as an authorized JavaScript origin and https://trinixan-sports.streamlit.app/oauth2callback as an authorized redirect URI.
3. In Streamlit Community Cloud, open the app's Settings → Secrets and add the [auth] section shown in .streamlit/secrets.toml.example. Generate a long random cookie_secret. Keep the client secret private; never commit it or paste it into chat.
4. Save the secrets and reboot the app. The Google sign-in control appears in the storefront header.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Deploy free

1. Push this project to a GitHub repository.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub and create an app from that repository. Select `streamlit_app.py` as the app file.
3. In the deploy dialog's **Secrets** settings, paste the same TOML values from `.streamlit/secrets.toml`. Do not upload or commit the local secrets file.
4. Deploy. The app will be available on a `streamlit.app` subdomain.
5. Open **Admin** in the app and sign in with the configured credentials. Delete the example products and add the store's real catalogue.

Streamlit Community Cloud and Supabase both require accounts that you own. I can finish the cloud setup once the GitHub and Supabase projects are connected and the app secrets have been entered in their dashboards; don't send secret keys or passwords in chat.
