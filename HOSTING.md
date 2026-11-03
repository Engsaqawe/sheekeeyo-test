# Namecheap Shared Hosting

The upload package is ready for cPanel Setup Python App (WSGI/Passenger).
It is not a live deployment: create the hosting database and enter private settings first.

## 1. Create and import the database

- In cPanel, use MySQL Database Wizard to create a database and database user.
- Grant that user all privileges on this database only. Keep the full cPanel-prefixed names.
- Import the supplied PRIVATE MySQL export using phpMyAdmin into the new database.
- The export contains reader records and password hashes. Never put it in public_html.
- Do not use the old development mysql_setup.sql or reset scripts.

## 2. Create the Python application

- Open Setup Python App. Choose Python 3.13 and Production mode.
- Application root: sheekeeye, outside public_html, for example /home/YOUR_CPANEL_USER/sheekeeye.
- Application URL: your domain at its root.
- Startup file: passenger_wsgi.py. Entry point: application.
- Upload the CONTENTS of the supplied hosted ready folder into this application root.
  Alternatively, extract sheekeeye-hosting.zip here, not inside an extra nested folder.
- Install requirements.txt using Run Pip Install in the application settings.
- Do not upload the entire local project, venv, .git, local .env, or private backups.

## 3. Private settings

Use .env.production.example as a checklist, not as real configuration.
Enter actual values in the application's cPanel environment variables:

- APP_ENV=production
- SECRET_KEY: a new unique random secret, at least 32 characters.
- DATABASE_URL: mysql+pymysql://USER:ENCODED_PASSWORD@localhost/DATABASE?charset=utf8mb4
- SITE_URL=https://sheekeeye.com
- ADMIN_URL: your chosen admin path, starting with /.
- ADMIN_NOTIFICATION_EMAIL, SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD,
  SMTP_FROM_EMAIL, SMTP_USE_TLS: your actual email settings.

URL-encode special characters in the database password. For Gmail use an app password,
not the normal account password. Never share these values or commit them to Git.
Generate a secret in the hosting terminal with:

```sh
python -c "import secrets; print(secrets.token_hex(32))"
```

## 4. Initialize and check

Activate the application's virtual environment using the command cPanel displays.
Change to the application root. Terminal commands need the same environment variables;
if cPanel does not pass them to Terminal, configure a private .env in this root with
permissions 600, outside public_html. Do not use the local development .env unchanged.

```sh
flask --app wsgi init-database
flask --app wsgi hosting-check
```

Initialization creates missing tables and updates the schema without removing existing
records. Imported admin accounts keep their current passwords. For a genuinely empty
database only, create an admin with the private interactive prompts:

```sh
flask --app wsgi create-admin
```

Enable SSL and HTTPS redirect in cPanel. Production sessions require HTTPS.
Ensure app/static/uploads is writable by the application's owner; do not use permissions 777.
Restart the Python application. Never enable debug mode or public detailed error pages.

## 5. Verify the live website

Check images, mobile reading, search, favorites, saved stories, login and verification,
welcome emails, story submission, contact messages and admin pages.
Send one real test email: hosting checks validate configuration, not delivery. Outbound
mail availability and limits depend on the hosting account.
Check that private settings and SQL backups cannot be reached from a browser.

Audit Logs record future admin sign-ins and changes to stories, categories and messages.
They do not reconstruct old actions or claim to be tamper-proof.

## Category thumbnails

Story thumbnails automatically use the category image in app/static/images/thumnails
when no custom cover is uploaded. Matching supports both Somali and English names.
The ten supplied images cover religion, dilemma, education, humor, legends, love,
proverbs, stories, technology and wisdom. Missing or misspelled category files and
unknown categories show no thumbnail; no other category image is substituted.
A custom uploaded image or existing image URL takes priority. Changing the
category updates the automatic thumbnail without changing database image records.

Category pages use readable URLs such as /diini and /xikmad. Older /category/ID
links redirect permanently to the matching named page. No new database column is needed.

Local verification: 125 Python checks and 34 browser-logic checks passed. One check was
skipped because the original Somali review document was already missing. Live hosting
and SMTP delivery still need to be checked after deployment.

Scrolling work is scheduled once per animation frame. Card images load lazily and
decode asynchronously; continuous card/pattern animations and fixed backgrounds
are disabled. Mobile blur and entrance animations are disabled to avoid delayed
content while scrolling. Original image files, custom covers and reading controls
are preserved. Actual scrolling performance still depends on device and browser.

## Google Search indexing

Set SITE_URL=https://sheekeeye.com in the hosting environment and restart the Python
App after updating source files. Keep HTTPS enabled and use cPanel redirects to send
the www hostname to the same preferred domain. Do not alter existing SSL settings.

Verify /robots.txt, /sitemap.xml, /sitemaps/pages.xml and /sitemaps/stories-1.xml.
The last URL exists when at least one story is published. Sitemap entries update
automatically when stories are published or removed. Drafts and account/search pages
are excluded. No database migration is required. Story popup URLs point to the normal
story URL with a canonical tag, and direct story links work without JavaScript.

In https://search.google.com/search-console:
1. Add the sheekeeye.com Domain property.
2. Copy Google's verification TXT record to the domain's active DNS provider.
   Use Namecheap/cPanel only if that is where the domain's DNS is managed.
   Keep all existing DNS and email records. Never invent the verification value.
3. Complete verification, then submit sitemap.xml in Sitemaps.
4. Inspect https://sheekeeye.com/ and important story/category URLs. Run the live
   URL test and request indexing where available.
5. Monitor indexing reports and search queries over the following weeks.

Google controls indexing, rankings, snippets and spelling matching. Technical SEO
does not guarantee indexing or first position. Publish substantial original Somali
stories; unpublish placeholder/test stories through the admin before promoting the
site. The application never removes existing stories automatically for SEO.

Reference: https://developers.google.com/search/docs/fundamentals/seo-starter-guide
Sitemaps: https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap

## Maintenance tools

Back up both MySQL and app/static/uploads privately. The local tests, review output and
old development files were archived separately, not included in the upload package.
Keep your local virtual environment for development; create a new environment on hosting.

```sh
python tools/build_hosting_package.py --output /PRIVATE/PATH/sheekeeye-hosting.zip
python tools/build_hosting_package.py --output /PRIVATE/PATH/sheekeeye-hosting.zip --folder "hosted ready"
python tools/export_mysql.py --output /PRIVATE/PATH/sheekeeye-mysql.sql
```

Official hosting instructions:
https://www.namecheap.com/support/knowledgebase/article.aspx/10048/2182/how-to-work-with-python-app/
