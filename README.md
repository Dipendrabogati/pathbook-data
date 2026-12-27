# Pathbook — Static Exam Notices, Portals & Data Feed

Public, zero-cost static JSON repository powering **Pathbook**'s competitive exam notices, official portal links, online application links, results, syllabus links, and future downloadable study packs.

Hosted on **GitHub Pages** so reads cost **\$0 Firestore reads** (cached on-device for 12 hours).

## One-Time GitHub Setup
1. Push this local repo to GitHub (`https://github.com/Dipendrabogati/pathbook-data`):
   ```bash
   git remote add origin https://github.com/Dipendrabogati/pathbook-data.git
   git push -u origin main
   ```
2. Open **GitHub → Settings → Pages → Build and deployment → Source** and choose **GitHub Actions**.
3. Confirm the workflow **Validate and Deploy to GitHub Pages** succeeds.
4. Copy the live URL:
   ```
   https://dipendrabogati.github.io/pathbook-data/notices.json
   ```
   *(When `pathbook.com.np` is active, you can optionally attach a custom subdomain such as `data.pathbook.com.np`.)*
5. Paste that URL into **Firebase Console → Remote Config → `exam_feed_url`** → **Publish changes**.

## Firebase Remote Config Parameters (Free Tier)
All app-level configuration lives in Remote Config instead of Firestore `app_settings/app_update` so startup checks use **\$0 Firestore reads**:

| Parameter Key | Type | Default | Purpose |
| --- | --- | --- | --- |
| `exam_feed_url` | String | `""` | Public HTTPS URL to this repo's `notices.json` |
| `biography_feed_url` | String | `""` | Public HTTPS URL to this repo's `biographies.json` |
| `quotes_feed_url` | String | `""` | Public HTTPS URL to this repo's `quotes.json` |
| `android_build_number` | Number | `0` | Latest Android build number for update prompt |
| `ios_build_number` | Number | `0` | Latest iOS build number for update prompt |
| `is_force` | Boolean | `false` | `true` forces users below latest build to update |
| `update_title` | String | `Update Available` | Title shown on update screen |
| `update_features` | JSON | `[]` | JSON array of "What's New" bullet strings |
| `android_latest_version` | String | `""` | Latest Android display version (e.g. `1.0.7`) |
| `ios_latest_version` | String | `""` | Latest iOS display version (e.g. `1.0.7`) |
| `rewarded_ad_show_count` | Number | `3` | Rewarded ad cadence counter |
| `notes_version` | Number | `0` | Copy your current Firestore `notes_version` here before releasing |

> Keep the old Firestore `app_settings/app_update` document until older installed app builds have updated. New builds read from Remote Config only.

## Adding or Updating Portals or Notices
1. Edit `notices.json`:
   - **`portals`** — evergreen official links: `id`, `organization`, `title`, `summary`, `category` (`portal | application | result | syllabus | admit_card | textbook`), `goalIds` (list from app `goals.json` or `all`), optional `actionLabel` (short button text such as `Apply Online` or `Check SEE Result`), optional `openMode` (`in_app | external`, default `in_app`), `url` (`https://...`).
   - **`notices`** — announcements & deadlines: `id`, `title`, `summary`, `type` (`vacancy | deadline | exam_date | result | syllabus | update`), `goalIds`, `date` (`YYYY-MM-DD`), optional `deadline` (`YYYY-MM-DD`), optional `pinned` (`true | false`), optional `openMode` (`in_app | external`, default `in_app`), `url` (`https://...`).
   - **`goalIds`** allowed values: `psc`, `driving`, `after-see`, `health-licence`, `technical-psc`, `engineering`, `medical`, `tsc`, `security`, `banking`, `all`.
2. Validate locally:
   ```bash
   python3 scripts/validate.py
   ```
3. Commit and push to `main` — GitHub Actions validates and automatically redeploys within ~30 seconds.


## Biographies Feed (`biographies.json`)
Single categorized bilingual (English + Nepali) JSON feed powering Pathbook's Biographies section:
```
https://dipendrabogati.github.io/pathbook-data/biographies.json
```
Paste that URL into **Firebase Console → Remote Config → `biography_feed_url`** → **Publish changes**.
- Categories live in the root `categories` array (`scientist`, `literature`, `politician`, `history_reformer`, `arts_sports` — add more anytime).
- Each entry in `biographies` has `id`, `category`, `region` (`nepal` | `world`), `lifespan`, `lifespanNp`, optional `imageUrl` (HTTPS Public Domain / CC-licensed only) + `imageCredit`, `searchTerms`, `sources`, and full bilingual `en` / `ne` objects (`name`, `tagline`, `birthPlace`, `summary`, `quickFacts`, `sections`, `timeline`, `notableWorks`, `quotes`).
- Validate locally with `python3 scripts/validate_biographies.py`.


## Quotes & Statements Feed (`quotes.json`)
Unified bilingual (English + Nepali) quotes and statements across 10 exam-ready categories (`inspirational`, `political`, `economics`, `science`, `education`, `governance_law`, `diplomacy_peace`, `philosophical`, `historical`, `literature`), with optional `bioId` cross-linking directly into `biographies.json`:
```
https://dipendrabogati.github.io/pathbook-data/quotes.json
```
Paste that URL into **Firebase Console → Remote Config → `quotes_feed_url`** → **Publish changes**.
- Validate locally with `python3 scripts/validate_quotes.py` (checks schema, duplicate IDs, and verifies every `bioId` exists in `biographies.json`).

## Disclaimer
Pathbook is an independent educational app and is not affiliated with, endorsed by, or authorized by the Government of Nepal, Lok Sewa Aayog (PSC), DoTM, CDC, CTEVT, TSC, Nepal Police, MEC, NHPC, NNC, IOE, or any government entity. Only link to official websites.
