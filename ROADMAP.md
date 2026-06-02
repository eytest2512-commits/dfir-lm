# Hayabusa + Prompt Dashboard — Complete Roadmap

> **Goal:** Upload Windows EVTX files, type plain-English prompts, get a CSV timeline back — without the user knowing Hayabusa is in the backend.
>
> **Your setup:** Mac (Apple Silicon / arm64), Hayabusa repo at `/Users/praneetkedilayam/hayabusa`

---

## How to use this doc

- Work **top to bottom**. Do not skip Phase 1.
- Tick off each checkbox as you finish.
- **Phase 1** = prove Hayabusa works on your Mac (1–2 hours, do this today).
- **Phases 2–4** = build your product (days / weeks).
- **Phase 5** = polish before real users see it.

---

## What you are building

```
┌──────────────────────────────────────────────────┐
│  FRONTEND (your website / app)                   │
│  • Upload EVTX files                             │
│  • Type prompt in plain English                  │
│  • View / download CSV results                   │
└────────────────────┬─────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────┐
│  BACKEND API (your server)                       │
│  • Save uploaded files                           │
│  • Call LLM agent (OpenAI / Claude / etc.)       │
│  • Run Hayabusa                                  │
│  • Return CSV to frontend                        │
└────────────────────┬─────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────┐
│  HAYABUSA (hidden engine — user never sees this) │
│  • Reads .evtx files                             │
│  • Applies thousands of detection rules          │
│  • Writes timeline.csv                           │
└──────────────────────────────────────────────────┘
```

---

## Pieces at a glance

| Piece | What it is | Who provides it |
|-------|-----------|-----------------|
| **EVTX files** | Windows event logs | User uploads |
| **Hayabusa** | Scanner program | You install on server |
| **Rules** | Detection rule book (thousands of YAML files) | Download separately |
| **CSV** | Spreadsheet of suspicious events | Hayabusa output |
| **Frontend** | Upload + prompt UI | You build |
| **Backend API** | Glue between UI and Hayabusa | You build |
| **LLM agent** | Translates English → Hayabusa command | OpenAI / Claude / Gemini |

> **Important:** Windows logs on a Mac is completely normal. Hayabusa runs on macOS and reads Windows logs from disk. You do NOT need a Windows machine to run the analysis.

---

---

# PHASE 1 — Get Hayabusa working on your Mac

**Goal:** Run one command → open `timeline.csv` in Excel / Numbers.  
**Time:** 1–2 hours.

---

## Step 1.1 — Create working folders

Open **Terminal** (Spotlight → type `Terminal`) and paste:

```bash
mkdir -p ~/hayabusa-engine
mkdir -p ~/hayabusa-test/evtx
mkdir -p ~/hayabusa-test/output
```

Your layout:

```
~/hayabusa-engine/        ← Hayabusa program lives here
~/hayabusa-test/
  evtx/                   ← Put .evtx files here
  output/                 ← CSV results go here
```

- [ ] Folders created

---

## Step 1.2 — Download Hayabusa (Mac binary)

1. Open: <https://github.com/Yamato-Security/hayabusa/releases>
2. Scroll to the **Assets** section of the latest release
3. Download the **Apple Silicon** Mac file (your Mac is arm64):
   - Look for: `hayabusa-*-mac-aarch64*.zip` or `*-aarch64-apple-darwin*.zip`
4. Double-click the `.zip` to unzip
5. Move the `hayabusa` file into `~/hayabusa-engine/`

```bash
# Example — adjust filename if it looks different
mv ~/Downloads/hayabusa ~/hayabusa-engine/
chmod +x ~/hayabusa-engine/hayabusa
```

6. **If macOS blocks it:** System Settings → Privacy & Security → Allow Anyway → try again

- [ ] `~/hayabusa-engine/hayabusa` exists
- [ ] `chmod +x` done

**Verify it works:**

```bash
~/hayabusa-engine/hayabusa --help
```

You should see help text. If you see "command not found", the path is wrong.

- [ ] `--help` shows output

---

## Step 1.3 — Install the rules (REQUIRED — rules folder is currently empty)

Hayabusa finds **nothing** without rules. Your `rules/` folder is empty right now.

**Run this in Terminal:**

```bash
cd /Users/praneetkedilayam/hayabusa
git submodule update --init --recursive
```

- Wait 2–10 minutes (downloads thousands of rule files from GitHub)

**Verify:**

```bash
ls /Users/praneetkedilayam/hayabusa/rules
```

You should see folders like `hayabusa/`, `sigma/`, `config/` — not an empty listing.

- [ ] Rules installed
- [ ] `rules/` has content (not empty)

---

## Step 1.4 — Get test EVTX files

You need at least one `.evtx` file to scan.

**Option A — Sample logs (easiest, recommended for first test):**

1. Open: <https://github.com/Yamato-Security/hayabusa-sample-evtx>
2. Click **Code → Download ZIP**
3. Unzip and move all `.evtx` files into:

```bash
~/hayabusa-test/evtx/
```

**Option B — Real Windows logs:**

Copy from a Windows machine:  
`C:\Windows\System32\winevt\Logs\` → grab `Security.evtx`, `System.evtx`, etc.  
Transfer via USB, cloud, or zip to your Mac.

- [ ] At least one `.evtx` file in `~/hayabusa-test/evtx/`

---

## Step 1.5 — Run your first scan

```bash
cd ~/hayabusa-engine

./hayabusa csv-timeline \
  -d ~/hayabusa-test/evtx \
  -r /Users/praneetkedilayam/hayabusa/rules \
  -o ~/hayabusa-test/output/timeline.csv \
  -w -q
```

| Flag | What it means |
|------|--------------|
| `-d` | Directory of EVTX files |
| `-r` | Where the rules folder is |
| `-o` | Where to save the output CSV |
| `-w` | Skip the interactive wizard (needed for automation later) |
| `-q` | Quiet mode |

**Single file instead of a folder:**

```bash
./hayabusa csv-timeline \
  -f ~/hayabusa-test/evtx/Security.evtx \
  -r /Users/praneetkedilayam/hayabusa/rules \
  -o ~/hayabusa-test/output/timeline.csv \
  -w -q
```

- [ ] Command completed without a fatal error
- [ ] `~/hayabusa-test/output/timeline.csv` exists
- [ ] Opened in Excel or Numbers and saw rows of events

---

## Step 1.6 — Troubleshooting Phase 1

| Problem | Fix |
|---------|-----|
| `command not found` | Use full path: `~/hayabusa-engine/hayabusa` |
| No rules loaded / 0 detections | Redo Step 1.3 — `rules/` is still empty |
| Could not load evtx | Check your `-d` or `-f` path — does the file exist? |
| Permission denied | Run `chmod +x ~/hayabusa-engine/hayabusa` |
| macOS security block | System Settings → Privacy & Security → Allow Anyway |
| Interactive wizard appears | Add `-w` flag to your command |

---

## Step 1.7 — Try other commands (optional, maps to future prompts)

```bash
# Search for a keyword
./hayabusa search \
  -d ~/hayabusa-test/evtx \
  -r /Users/praneetkedilayam/hayabusa/rules \
  -k "failed" -w -q

# Logon summary
./hayabusa logon-summary \
  -d ~/hayabusa-test/evtx -w -q

# Event ID frequency
./hayabusa eid-metrics \
  -d ~/hayabusa-test/evtx -w -q
```

These are what the AI agent will call later based on user prompts.

- [ ] Phase 1 COMPLETE — Hayabusa works and produces a CSV

---

---

# PHASE 2 — Backend API

**Goal:** An API endpoint that accepts EVTX upload, runs Hayabusa, and returns CSV.  
**Time:** 2–5 days.

---

## Step 2.1 — Choose your stack

| Layer | Recommended choice | Notes |
|-------|--------------------|-------|
| Language | **Python** | Easiest to prototype |
| Framework | **FastAPI** | Simple, fast, modern |
| Storage (MVP) | Local folders on disk | Upgrade to S3 later |
| Jobs (MVP) | Synchronous (wait for scan) | Add queue later |

- [ ] Stack decided

---

## Step 2.2 — Set up backend project

```bash
mkdir -p ~/hayabusa-dashboard/backend
cd ~/hayabusa-dashboard/backend
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn python-multipart
```

- [ ] Project folder created
- [ ] Dependencies installed

---

## Step 2.3 — Folder structure

```
~/hayabusa-dashboard/
  backend/
    main.py               ← API entry point
    hayabusa_runner.py    ← Runs Hayabusa as subprocess
    requirements.txt
  jobs/                   ← One folder per uploaded job
    {job-id}/
      evtx/               ← Uploaded .evtx files
      output/
        timeline.csv      ← Result
  frontend/               ← Phase 3
```

---

## Step 2.4 — Core API endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `POST` | `/api/jobs` | Upload EVTX files, create job |
| `GET` | `/api/jobs/{id}` | Check job status |
| `GET` | `/api/jobs/{id}/download` | Download timeline CSV |
| `POST` | `/api/jobs/{id}/analyze` | Run scan (with prompt in Phase 4) |

**MVP flow (no AI yet):**

1. `POST /api/jobs` — save files to `jobs/{id}/evtx/`
2. Run Hayabusa:

```bash
~/hayabusa-engine/hayabusa csv-timeline \
  -d jobs/{id}/evtx \
  -r /Users/praneetkedilayam/hayabusa/rules \
  -o jobs/{id}/output/timeline.csv \
  -w -q
```

3. Return `timeline.csv` to the client

- [ ] Upload endpoint saves files
- [ ] Hayabusa subprocess runs from API call
- [ ] CSV returned via download endpoint

---

## Step 2.5 — Safety rules

- Never pass raw user text directly to the shell command
- Keep all file paths inside `jobs/{id}/` (no path escape)
- Set a timeout (e.g. 30 minutes max per scan)
- Log Hayabusa stdout/stderr server-side only (never show raw output to users)

- [ ] Path sandboxing in place
- [ ] Timeout configured

---

## Step 2.6 — Test without a frontend

Use **curl** or **Postman**:

```bash
curl -X POST http://localhost:8000/api/jobs \
  -F "files=@/path/to/test.evtx"
```

- [ ] End-to-end API test passes

---

---

# PHASE 3 — Frontend

**Goal:** A web page to upload EVTX, see results, download CSV.  
**Time:** 2–5 days.

---

## Step 3.1 — Choose frontend

| Option | Notes |
|--------|-------|
| **Next.js (React)** | Good default; easy deploy to Vercel |
| **Vite + React** | Lightweight, fast to start |
| **Plain HTML + JS** | Fastest MVP with no framework |

- [ ] Frontend choice made

---

## Step 3.2 — Three screens (minimum)

**Screen 1 — Upload:**
- Drag-and-drop or file picker for `.evtx` / `.zip`
- "Start Analysis" button

**Screen 2 — Processing:**
- "Analyzing your logs…" spinner
- Poll `GET /api/jobs/{id}` every few seconds

**Screen 3 — Results:**
- Preview table of CSV rows (first 50 rows is fine)
- "Download Full CSV" button
- Your branding only — no mention of Hayabusa

- [ ] Upload screen
- [ ] Loading / progress screen
- [ ] Results table + download

---

## Step 3.3 — Connect frontend to backend

- API base URL: `http://localhost:8000` in development
- Enable CORS on the backend
- Show friendly error messages ("Analysis failed, please try again")

- [ ] Upload works from browser
- [ ] Full browser → CSV flow end-to-end

---

---

# PHASE 4 — LLM Agent (plain-English prompts)

**Goal:** User types "find suspicious events" → agent picks the correct Hayabusa command.  
**Time:** 2–3 days.

---

## Step 4.1 — Get an LLM API key

Pick one:

- [ ] OpenAI — <https://platform.openai.com>
- [ ] Anthropic (Claude) — <https://www.anthropic.com>
- [ ] Google Gemini — <https://aistudio.google.com>

Store as an environment variable on the server — never in frontend code:

```bash
export OPENAI_API_KEY="sk-..."
```

- [ ] API key obtained and stored server-side only

---

## Step 4.2 — Define agent tools (structured output — not free-form shell)

The LLM calls fixed **tools**, not raw shell commands.

| Tool | User prompts that trigger it | Hayabusa command |
|------|------------------------------|-----------------|
| `run_timeline` | "Analyze logs", "Find suspicious events", "Full scan" | `csv-timeline` |
| `run_search` | "Search for mimikatz", "Find failed logins", "Look for X" | `search -k "..."` |
| `run_logon_summary` | "Show logon failures", "Who logged in?" | `logon-summary` |
| `run_eid_metrics` | "Most common event IDs", "Event statistics" | `eid-metrics` |

Each tool returns typed parameters your backend validates before touching Hayabusa:

```json
{
  "command": "csv-timeline",
  "min_level": "medium",
  "timeline_start": "2024-01-01",
  "timeline_end": "2024-12-31",
  "include_computer": "SERVER01"
}
```

- [ ] Tool schema defined
- [ ] Backend validates all tool parameters before running Hayabusa

---

## Step 4.3 — Prompt → execute flow

1. User uploads EVTX + types: *"Find suspicious events from last 7 days"*
2. Frontend sends prompt + job ID → `POST /api/jobs/{id}/analyze`
3. Backend sends prompt to LLM with tool definitions
4. LLM returns structured tool call (e.g. `run_timeline` with date range)
5. Backend builds Hayabusa command from tool output
6. Backend runs Hayabusa
7. (Optional) Backend asks LLM to write a plain-English summary of results
8. Frontend shows: summary paragraph + results table + download button

- [ ] Prompt changes which Hayabusa command runs
- [ ] Plain-English summary shown
- [ ] User-facing copy uses only your product name

---

---

# PHASE 5 — Production (before real users)

---

## Step 5.1 — Hosting

| Component | Development | Production |
|-----------|-------------|------------|
| Hayabusa + API | Your Mac | Linux VPS (AWS EC2, DigitalOcean, etc.) |
| Frontend | localhost | Vercel, Netlify, or same server |
| File storage | Local disk | AWS S3 / Google Cloud Storage |

- [ ] Production host chosen and provisioned

---

## Step 5.2 — Async jobs (for large log sets)

Large EVTX sets can take minutes.

- Add a job queue (Redis + Celery, or a simple task table in DB)
- `GET /api/jobs/{id}` returns `{ "status": "running" }` while scan is in progress
- Browser polls until `"status": "done"`

- [ ] Long scans do not time out the browser

---

## Step 5.3 — Security checklist

- [ ] HTTPS on all endpoints
- [ ] Auth / login if multiple users
- [ ] Upload size limits
- [ ] All files sandboxed inside `jobs/{id}/` — no path traversal possible
- [ ] Auto-delete job files after N days
- [ ] LLM API key only on server, never in frontend

---

## Step 5.4 — Keep rules up to date

```bash
# Run periodically on the server
~/hayabusa-engine/hayabusa update-rules
```

Or pin a specific rules version per job for reproducibility.

- [ ] Rules update schedule documented

---

## Step 5.5 — Anti-virus on servers

Rule `.yml` files can trigger AV false positives (they contain signatures like "mimikatz").

If AV blocks the rules on your server:
- Use the [hayabusa-encoded-rules](https://github.com/Yamato-Security/hayabusa-encoded-rules) live-response package instead
- Or add AV exclusions on the worker directory

- [ ] AV strategy decided

---

## Step 5.6 — Legal note (Hayabusa is AGPL-3.0)

Hayabusa uses the AGPL-3.0 open-source license. If you run it as a service over the network, this license may require you to make your source code available. Get a legal review before launching a paid SaaS product.

- [ ] Legal review scheduled (if commercial)

---

---

# QUICK REFERENCE — Commands you will use often

```bash
# First-time rules install
cd /Users/praneetkedilayam/hayabusa
git submodule update --init --recursive

# Update rules later
~/hayabusa-engine/hayabusa update-rules

# Full timeline scan
~/hayabusa-engine/hayabusa csv-timeline \
  -d ~/hayabusa-test/evtx \
  -r /Users/praneetkedilayam/hayabusa/rules \
  -o ~/hayabusa-test/output/timeline.csv \
  -w -q

# Keyword search
~/hayabusa-engine/hayabusa search \
  -d ~/hayabusa-test/evtx \
  -r /Users/praneetkedilayam/hayabusa/rules \
  -k "YOUR_KEYWORD" -w -q

# Logon summary
~/hayabusa-engine/hayabusa logon-summary \
  -d ~/hayabusa-test/evtx -w -q
```

---

# PHASE COMPLETION GATE

| Done with... | Move to next phase when... |
|--------------|---------------------------|
| **Phase 1** | `timeline.csv` opens in Excel from a manual command |
| **Phase 2** | `curl` upload returns a working CSV via the API |
| **Phase 3** | Full browser upload → table → download works |
| **Phase 4** | English prompt changes scan behavior correctly |
| **Phase 5** | Deployed, HTTPS, auth, tested with real users |

---

# TIME ESTIMATE

| Phase | Effort |
|-------|--------|
| Phase 1 | 1–2 hours |
| Phase 2 | 2–5 days |
| Phase 3 | 2–5 days |
| Phase 4 | 2–3 days |
| Phase 5 | Ongoing before launch |

**Realistic working MVP (upload + prompt + CSV in browser): 1–2 weeks for one developer.**

---

# YOUR NEXT 3 ACTIONS — DO THESE NOW

1. **Download Hayabusa Mac binary** (Apple Silicon / aarch64) from the releases page → put in `~/hayabusa-engine/`
2. **Install rules** — open Terminal and run:
   ```bash
   cd /Users/praneetkedilayam/hayabusa && git submodule update --init --recursive
   ```
3. **Get sample EVTX** from <https://github.com/Yamato-Security/hayabusa-sample-evtx> → run the scan in Step 1.5 → open the CSV

**Do not move to Phase 2 until Phase 1 produces a CSV.**
