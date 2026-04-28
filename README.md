# HydroPoint KB Health Dashboard

Live dashboard for the Helpjuice KB cleanup project.

## Files

- `index.html` — The dashboard (single file, no build tools needed)
- `data.json` — All dashboard data (edit this to update the dashboard)

## Deploy to GitHub Pages (5 minutes)

### Step 1: Create a GitHub repo

1. Go to [github.com/new](https://github.com/new)
2. Name it `kb-dashboard` (or whatever you want)
3. Set it to **Public** (required for free GitHub Pages)
4. Click **Create repository**

### Step 2: Upload the files

1. Click **"uploading an existing file"** on the empty repo page
2. Drag in both `index.html` and `data.json`
3. Click **Commit changes**

### Step 3: Enable GitHub Pages

1. Go to **Settings** → **Pages** (in the left sidebar)
2. Under "Source", select **Deploy from a branch**
3. Branch: **main**, folder: **/ (root)**
4. Click **Save**
5. Wait 1-2 minutes, then your dashboard is live at:
   `https://YOUR-USERNAME.github.io/kb-dashboard/`

### Step 4: Share the URL

Send the URL to Chris and Janata. They can bookmark it and check anytime.

## Updating the Dashboard Weekly

### Quick update (edit on GitHub directly)

1. Go to your repo on GitHub
2. Click `data.json`
3. Click the pencil icon (Edit)
4. Update the numbers
5. Click **Commit changes**
6. Dashboard updates automatically in ~1 minute

### Update via Claude Code

Run your weekly queries, then have Claude Code output a new `data.json` with
fresh numbers. Copy it to the repo.

### What to update in data.json

- `lastUpdated` — today's date
- `kbSize` — total/published/english/spanish counts (from HJ CSV export)
- `freshness` — age distribution (from CSV updated_at dates)
- `cleanupProgress.items` — status counts (from your smartsheet tracker)
- `smartsheetTracker` — resolved/remaining counts
- `teamOwnership` — owner counts (from Janata's tracker)
- `worstArticles` — top disliked articles (from HJ analytics export)
- `contentGaps` — search gaps (from HJ search export)
- `aiReadiness` — blocker counts (from issue scan results)

## Embedding in Smartsheet

1. Open your Smartsheet dashboard
2. Click **Edit** → **Add Widget** → **Web Content**
3. Paste the GitHub Pages URL
4. Resize the widget to fill the dashboard
5. Save

Now the team sees the polished dashboard inside Smartsheet.
