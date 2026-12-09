# Bellhaven CRM Sync: Documentation

## 1. Purpose

Bellhaven Senior Living operates communities that are listed on its public website. The CRM stores an account for each community and links it to the parent company (`parent_id`). Ownership and details change over time, so the CRM can drift from the website.

This project reads the website, reads the CRM, and compares them. Later stages will propose changes for a person to approve. Nothing is written to the CRM by the scraper or the comparison step.

## 2. Current status

| Stage | File | Status | Writes to CRM? |
|---|---|---|---|
| Scrape communities | `scrape.py` | Working | No |
| Read CRM accounts | `crm.py` | Written, verify response shape | No |
| Compare website with CRM | `compare.py` | Written, read only | No |
| Build proposals | `main.py` | Not updated yet | No (saves to local DB) |
| Review proposals | `review.py` | Not updated yet | No |
| Apply approved changes | `apply.py` | Not updated yet | Yes, only with `--execute` |

## 3. Frameworks and libraries

| Library | Used for | Why |
|---|---|---|
| Python 3.10+ | Language | Simple, readable, standard for scripts |
| `requests` | HTTP calls to the website and CRM API | Simple, reliable, clear timeouts and status checks |
| `beautifulsoup4` | Parsing the website HTML | Easy to read and adjust when the page changes |
| `python-dotenv` | Loads `CRM_TOKEN` from `.env` | Keeps the secret out of the code |
| `difflib` (standard library) | Name similarity for matching | No extra install, easy to explain |
| `sqlite3` (standard library, later) | Stores proposals and decisions | Simple local file, no server needed |
| `json` (standard library) | Saves `communities.json` | Human-readable intermediate data |

Not used: a web framework, a database server, Playwright, or any LLM. The website data is server-rendered HTML, so a plain HTTP request is enough.

## 4. Files

```
bellhaven/
├── .env              secret token (never committed)
├── .gitignore
├── requirements.txt
├── config.py         URLs, token, parent name
├── crm.py            CRM API client (read only so far)
├── scrape.py         website scraper, writes communities.json
├── compare.py        read only comparison, prints matches
├── communities.json  output of scrape.py (generated)
├── sop.py            billing rule (later)
├── db.py             SQLite proposal store (later)
├── main.py           builds proposals (later)
├── review.py         terminal approval (later)
└── apply.py          writes approved changes (later)
```

## 5. Configuration (`config.py`)

- `SITE_URL`: the Bellhaven website root.
- `COMMUNITIES_URL`: `SITE_URL + "/communities"`. The list page.
- `CRM_URL`: the CRM API base, `/api/v1`.
- `CRM_TOKEN`: read from `.env` or the environment. The program stops if it is missing.
- `PARENT_NAME`: the parent company's account name in the CRM. Must match exactly.

The URLs are public and safe to commit. The token must never be committed or pasted into code, docs, or chats.

## 6. Website scraping (`scrape.py`)

### How the page is structured

1. `/communities` lists every community inside an element with class `cardgrid`. Each card has a link to its detail page, for example `/communities/bellhaven-of-maplewood`.
2. Each detail page has an `<h1>` with the community name, followed by labeled sections:
   - `Address` (street on one line, then `City, ST ZIP`)
   - `Care Offerings` (one or more lines)
   - `Administrator` (one line)
   - `Phone` (one line)

### Steps

1. `get_detail_links()` requests `/communities`, finds links inside `.cardgrid`, and keeps those that point to `/communities/...`.
2. For each link, `parse_detail()`:
   - takes the name from `<h1>`,
   - converts the page into text lines,
   - starts a field when it sees a label, and collects lines until the next label,
   - for `Administrator` and `Phone`, keeps only the first line,
   - splits the last address line into city, state, and ZIP with a regular expression.
3. The results are written to `communities.json`.

### Output record

```json
{
  "name": "Bellhaven of Maplewood",
  "href": "https://.../communities/bellhaven-of-maplewood",
  "street": "++++++++++",
  "city": "_____",
  "state": "____",
  "zip": "______",
  "care_offerings": ["______"],
  "administrator": "______",
  "phone": "(***)-***-****"
}
```

### Safety behavior

- Requests have timeouts and check HTTP status.
- A 0.5 second pause between detail pages avoids overloading the server.
- The scraper only reads. It does not send any data to the website.

### Known limits

- Selectors and labels are based on the sample page. If the site changes its layout, the parser needs updating.
- If a page has no `<h1>`, the name is empty.
- Addresses that don't end in `City, ST ZIP` keep the full text in `street`.

## 7. CRM access (`crm.py`)

### How it is used

- Base URL: `CRM_URL` from `config.py`.
- Auth: header `Authorization: Bearer <token>`.
- Endpoint used: `GET /accounts` (list all accounts).
- Only GET requests are made at this stage.

### Assumptions to verify

| Item | Assumed | How to check |
|---|---|---|
| List endpoint | `GET /accounts` | Open `/api/docs` |
| List shape | A JSON list, or a dict with `data`, `items`, `accounts`, or `results` | Run the curl test below |
| Account fields | `id`, `name`, `address`, `city`, `state`, `zip`, `parent_id`, `status` | `compare.py` prints the field names |
| Revenue and AR fields | `lifetime_revenue`, `outstanding_ar` (used later) | Inspect one account |

### Curl test

```bash
set -a; source .env; set +a
curl -sS -H "Authorization: Bearer $CRM_TOKEN" \
  "https://analyst-assessment-production.up.railway.app/api/v1/accounts" | head -c 800
```

Never use `curl -v` in shared output, because it prints the Authorization header.

### Errors

- `401`: token is wrong or was rotated.
- `404`: endpoint path differs. Check `/api/docs`.
- Unexpected shape: `crm.py` raises an error that lists the keys it found.

## 8. Comparison (`compare.py`)

1. Loads `communities.json`.
2. Loads CRM accounts with `crm.list_accounts()`.
3. For each community, finds the most similar CRM account name using `difflib.SequenceMatcher` on lowercased, whitespace-normalized text.
4. Prints the best match, its score, its CRM id, and its `parent_id`.
5. Counts CRM accounts whose name equals `PARENT_NAME`.

It changes nothing. Scores near 1.00 indicate an existing account with the same name. Low scores or `NO MATCH` indicate a possible new community or a naming difference.

## 9. Planned next steps

1. Confirm field names from `compare.py` output and adjust `crm.py` if needed.
2. Add the matching rules (address and ZIP checks, not only name) in `main.py`.
3. Save proposals to SQLite with a fingerprint, so re-runs don't repeat decisions.
4. Apply the billing rule: revenue > 0 and outstanding AR > 0 creates a successor account and sets `chow_current_account` on the old one. Otherwise re-parent.
5. Build the review step and the apply step with a dry-run default.

## 10. Security notes

- The token lives only in `.env`, which is listed in `.gitignore`.
- Rotate the token if it was pasted into any chat, file, or screenshot.
- The scraper and comparison make only read requests.
- Writes will require an explicit `--execute` flag and a recorded human approval.

## 11. Running

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scrape.py                   # writes communities.json
python compare.py                  # read only comparison
```