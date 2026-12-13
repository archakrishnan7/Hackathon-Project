# Truthly — Human News and Claim Verification

Truthly lets people browse news, save and submit articles, ask for claims to be checked, and have trusted human Verifiers record evidence and decisions. Submitted, draft, and under-review items are never presented as confirmed news.

## Technology

- Python, Django, Django templates, and responsive CSS
- PostgreSQL through Django ORM
- Django authentication and local media uploads
- No external live-news or AI-image detection integration is included
- No real DAM or legacy Java API is configured; `news/dam.py` contains a clearly labeled mock/demo service
- Uses a local scikit-learn demo text classifier. It is not an external news-assessment or fact-check API.

## Truthly pages

- `/` — welcome page
- `/feed/` — public news feed with category filtering
- `/submit/` — save article drafts or submit articles for review
- `/verify-claim/` — send a claim, link, context, and optional media to human Verifiers
- `/my-reports/` — drafts, submitted articles, and claim-check requests
- `/profile/` — signed-in account details
- `/review/` — Verifier-only review queue
- `/admin/` — Django administration

Submitted articles remain unpublished until a Verifier selects `Verified`. Draft articles are private to their submitter. Claim requests are never automatically labeled true or false.

When an upload has no configured image detector or independent license/DAM record, Truthly saves the file and clearly reports “AI check unavailable” and “License unknown — needs review.” User-entered license source and expiry details are saved as unconfirmed user information.

## Mock DAM and integration limits

`news/dam.py` defines a small `DamService` interface and a `DemoDamService`. The demo implementation only returns explicitly labeled mock metadata. It does not contact a real DAM server or legacy Java API.

To connect a real DAM, replace `DemoDamService.lookup()` with the newsroom endpoint/legacy Java connector, keep the interface unchanged, and configure credentials through environment variables. No credentials are stored in source code.

## Local synthetic demo classifier

Truthly trains a TF-IDF and Logistic Regression Pipeline from `truthly_synthetic_news_demo_dataset.csv`.

```powershell
.\\.venv\\Scripts\\python.exe manage.py train_classifier
```

The result is local and separate from Verifier conclusions:

- `Demo model prediction: REAL`
- `Demo model prediction: FAKE`

The display disclaimer is: “This prediction is generated from synthetic training data and is not confirmation of factual truth.”

Uploaded media is not sent to an external image service. Truthly compares SHA-256 checksums only against existing media and DAM records and shows possible duplicate/source matches without making truth or licensing claims.

## Request a News Check workflow

Open **Request a News Check** from the signed-in profile menu. A submission needs at least one of:

- A news link
- An uploaded image
- Claim text

The form also accepts context, location, approximate date, source type, and optional user-provided photo/license details. Truthly saves the request before running the local classifier.

The text classifier does not assess whether an uploaded image or video is genuine, AI-generated, or licensed. Truthly separately checks its own photo-license records or mock DAM data. The unknown-match message is “License unknown — no matching DAM record.” No match does not prove that the owner has no license. User-entered details are unverified.

## Demo license catalog

The database-backed demo catalog is registered in Django Admin through `DamLicenseRecord`. Seeded demo asset IDs are:

- `DEMO-VALID-001`: valid with a future expiry
- `DEMO-EXPIRED-001`: expired
- `DEMO-REGION-001`: restricted to India

Unknown assets remain unmatched unless an exact asset ID or SHA-256 checksum is present in the catalog. The DAM lookup never matches by filename. A real on-premise Java DAM connector belongs in `news/dam.py`, behind `DamService.lookup()`.

To register a known test image, upload it once and copy its SHA-256 from Truthly's saved `UploadedMedia` record or calculate the file checksum locally with PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 .\path\to\image.jpg).Hash.ToLower()
```

Then add a `DamLicenseRecord` in Django Admin with that exact checksum and confirmed rights details. Seeded records are demo data only and do not represent real image licenses.

Run the license-expiry alert command manually or schedule it daily:

```powershell
.\\.venv\\Scripts\\python.exe manage.py check_license_expiry
```

## 1. Set up Python

Windows PowerShell:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 2. Configure PostgreSQL

Copy `.env.example` to `.env` and replace placeholder values if needed. Django reads these variables directly in `newsproject/settings.py`.

With Docker:

```powershell
docker compose up -d db
```

The Compose database uses `news_verification`, user `news_app`, password `change-me`, port `5432`. On a normal PostgreSQL installation, create the database and user, then set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`.

Windows PowerShell example:

```powershell
$env:DJANGO_SECRET_KEY="local-development-key"
$env:DJANGO_DEBUG="true"
$env:DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost"
$env:POSTGRES_DB="news_verification"
$env:POSTGRES_USER="news_app"
$env:POSTGRES_PASSWORD="change-me"
$env:POSTGRES_HOST="127.0.0.1"
$env:POSTGRES_PORT="5432"
```

If you do not want to set environment variables in PowerShell each time, create a local `.env` file and load it with your terminal before starting Django. The project itself does not require or install a secret-loading package.

## 3. Run migrations

```powershell
python manage.py migrate
```

## 4. Create demo data

This command is for development only:

```powershell
python manage.py seed_demo
```

It creates:

- Demo User: `demo_user` / `DemoUser123!`
- Demo Verifier: `demo_verifier` / `DemoVerifier123!`
- Sample Submitted and Verified reports

## 5. Start the app

```powershell
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Demo sign-ins

| Role | Username | Password |
|---|---|---|
| User | `demo_user` | `DemoUser123!` |
| Verifier | `demo_verifier` | `DemoVerifier123!` |

New public registrations receive the `User` group. Assign Verifier access through Django Admin (`/admin/`) by adding a trusted account to the `Verifier` group. Administrators can also assign permissions directly.

Uploads are stored locally in `media/reports/`. JPG, PNG, GIF, MP4, and WebM files up to 25 MB are allowed.
