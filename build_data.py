#!/usr/bin/env python3
"""
Build dashboard data.json + resolved_archive.json from:
- /Users/gabrielelliott/Documents/KB Working/Deliverables/unified_kb_scan.xlsx
- existing data.json (Janata's tracker numbers, KB size, etc.)

Run from this directory: python3 build_data.py
"""
import openpyxl, json, hashlib, re, random
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
SCAN = Path('/Users/gabrielelliott/Documents/KB Working/Deliverables/unified_kb_scan.xlsx')

random.seed(42)
TODAY = datetime(2026, 4, 29)

# --- product line classification ---
def classify_product(title):
    t = (title or '').lower()
    if any(k in t for k in ['weathertrak', 'wt ', 'climate center', 'et pro', 'et plus', 'central control', 'ccrp']):
        return 'WeatherTRAK'
    if any(k in t for k in ['basestation', 'basemanager', 'baseline', ' bl ', 'decoder', 'biswr', 'bistr',
                            'oxr', 'lc+', 'substation', 'bl-', '3200', '1000', '6000', 'flowstation', 'h2o 2-wire']):
        return 'Baseline'
    if any(k in t for k in ['watercompass', 'water compass', 'fm300', 'fm350']):
        return 'WaterCompass'
    return 'General'

# --- helpers ---
def url_from_hyperlink(raw):
    if not raw: return None
    m = re.search(r'=HYPERLINK\("([^"]+)"', raw)
    return m.group(1) if m else raw

def issue_id(article_id, kind, token):
    kind_slug = re.sub(r'[^a-z0-9]+', '_', (kind or '').lower()).strip('_') or 'issue'
    h = hashlib.sha256(f"{article_id}|{kind}|{token or ''}".encode()).hexdigest()[:8]
    return f"{article_id}_{kind_slug}_{h}"

def random_owner():
    # Weighted: scan findings are mostly unowned for prototype
    return random.choices(
        [None, 'Janatta V.', 'Sam B.', 'Evan Y.', 'Shay C.', 'Manny R.', 'Gabe E.'],
        weights=[60, 12, 6, 6, 6, 5, 5]
    )[0]

def random_sme(product):
    if random.random() < 0.4: return None
    return {'Baseline': 'Brandon S.', 'WeatherTRAK': 'Jonathan H.', 'WaterCompass': 'Pedro M.'}.get(product)

def date_str(dt):
    return dt.strftime('%Y-%m-%d')

# --- read scan ---
wb = openpyxl.load_workbook(SCAN, read_only=True, data_only=False)
ws = wb['All Findings']
header = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
COLS = {h: i for i, h in enumerate(header)}

findings = []
for row in ws.iter_rows(min_row=2, values_only=True):
    if not row[0]: continue
    title = row[COLS['Article Title']]
    article_id = row[COLS['Article ID']]
    url = url_from_hyperlink(row[COLS['URL']])
    audience = row[COLS['Audience']]  # 'public' / 'internal'
    views = row[COLS['Views']] or 0
    tag = row[COLS['Tag']]
    kind = row[COLS['Kind']]
    confidence = row[COLS['Confidence']]
    token = row[COLS['Token']]
    suggestion = row[COLS['Suggestion']]
    context = row[COLS['Context']]
    tracker_status = row[COLS['Tracker Status']] or 'Not tracked'
    language = row[COLS['Language']]

    product = classify_product(title)
    iid = issue_id(article_id, kind, token)

    # Dates: fake dateOpened, last_updated for tracked items
    if tracker_status != 'Not tracked':
        opened = TODAY - timedelta(days=random.randint(20, 90))
        updated = opened + timedelta(days=random.randint(0, 25))
    else:
        opened = TODAY - timedelta(days=random.randint(0, 14))
        updated = opened

    # SME / PM fields
    sme_required = tracker_status in ('Needs SME', 'Needs SME Review', 'Needs Transcription', 'Partially Verified')
    sme_assigned = random_sme(product) if sme_required else None
    sme_notified = sme_assigned is not None and random.random() < 0.7
    sme_notified_date = None
    if sme_notified:
        # Some are stale: > 14 days ago
        days_back = random.choice([3, 7, 10, 16, 22, 35]) if random.random() < 0.5 else random.randint(1, 30)
        sme_notified_date = date_str(TODAY - timedelta(days=days_back))

    pm_approval = 'Not Required'
    pm_approval_date = None
    if audience == 'internal' and tracker_status not in ('Not tracked', 'Done', 'Dropped'):
        pm_approval = random.choices(['Not Required', 'Pending', 'Approved'], weights=[3, 3, 2])[0]
        if pm_approval != 'Not Required':
            pm_approval_date = date_str(TODAY - timedelta(days=random.randint(1, 20)))

    owner = random_owner() if tracker_status != 'Not tracked' else None

    f = {
        'issueId': iid,
        'articleId': article_id,
        'articleTitle': title,
        'articleUrl': url,
        'language': language,
        'audience': (audience or '').lower(),
        'views': views,
        'tag': tag,
        'kind': kind,
        'confidence': confidence,
        'token': token,
        'suggestion': suggestion,
        'context': context,
        'productLine': product,
        'productLineSource': 'derived',
        'trackerStatus': tracker_status,
        'currentOwner': owner,
        'smeRequired': sme_required,
        'smeAssigned': sme_assigned,
        'smeNotified': sme_notified,
        'smeNotifiedDate': sme_notified_date,
        'pmApproval': pm_approval,
        'pmApprovalDate': pm_approval_date,
        'dateOpened': date_str(opened),
        'lastUpdated': date_str(updated),
        'notes': '',
    }
    findings.append(f)

# --- compute priority from view distribution ---
sorted_views = sorted(set(f['views'] for f in findings), reverse=True)
n = len(sorted_views)
high_cut = sorted_views[max(0, int(n * 0.10))]
med_cut = sorted_views[max(0, int(n * 0.40))]

for f in findings:
    v = f['views']
    if v >= high_cut: p = 'High'
    elif v >= med_cut: p = 'Medium'
    else: p = 'Low'
    # Bump if confidence high + dislikes-equivalent (we don't have dislikes per-finding, skip)
    f['priority'] = p

# --- split open / resolved / archive ---
RESOLVED_STATUSES = {'Done', 'Verified Clean', 'No Issues Found', 'Dropped'}
issues_open = [f for f in findings if f['trackerStatus'] not in RESOLVED_STATUSES]
issues_resolved_all = [f for f in findings if f['trackerStatus'] in RESOLVED_STATUSES]

# Assign resolvedDate / resolvedBy to resolved items, distribute across past 180 days
RESOLVERS = ['Gabe E.', 'Janatta V.', 'Sam B.', 'Evan Y.', 'Shay C.']
for f in issues_resolved_all:
    days_back = random.randint(1, 180)
    f['resolvedDate'] = date_str(TODAY - timedelta(days=days_back))
    f['resolvedBy'] = random.choice(RESOLVERS)

# 90-day cutoff
cutoff = TODAY - timedelta(days=90)
issues_resolved_recent = [f for f in issues_resolved_all if datetime.strptime(f['resolvedDate'], '%Y-%m-%d') >= cutoff]
issues_resolved_archive = [f for f in issues_resolved_all if datetime.strptime(f['resolvedDate'], '%Y-%m-%d') < cutoff]

# --- unified Cleanup Progress ---
# Roll up findings to article-level. Janata's status overrides scan-derived if she has the article.
# Janata's existing 286-article tracker (from current data.json cleanupProgress) is broken down by status,
# but doesn't enumerate articles. For the unified rollup, we synthesize: 286 articles distributed across
# Janata's status counts (since we don't have her per-article data), then add scan-only articles as "Not tracked".
existing = json.loads((HERE / 'data.json').read_text())
janata_status_counts = {item['label']: item['count'] for item in existing['cleanupProgress']['items']}

# Articles that have findings (rolled up):
articles_with_findings = defaultdict(list)
for f in findings:
    articles_with_findings[f['articleId']].append(f)

# For each article with findings, derive an article-level status:
# - If all findings are in RESOLVED_STATUSES → 'Done'
# - Else use the "worst" un-resolved status from its findings, in priority order
STATUS_PRIORITY = ['Needs SME', 'Needs Transcription', 'Needs SME Review', 'Partially Verified', 'Not tracked', 'Dropped', 'Verified Clean', 'Done']
def article_status(fs):
    statuses = [x['trackerStatus'] for x in fs]
    for s in STATUS_PRIORITY:
        if s in statuses:
            return s
    return 'Not tracked'

article_rollup = []
for aid, fs in articles_with_findings.items():
    article_rollup.append({
        'articleId': aid,
        'articleTitle': fs[0]['articleTitle'],
        'articleUrl': fs[0]['articleUrl'],
        'productLine': fs[0]['productLine'],
        'audience': fs[0]['audience'],
        'views': fs[0]['views'],
        'findingCount': len(fs),
        'status': article_status(fs),
        'inJanataTracker': False,  # placeholder; in real run, cross-reference
    })

# Article-level status distribution (unified):
unified_counts = Counter(a['status'] for a in article_rollup)

# Add Janata's "No Issues Found" / "Verified Clean" / "Done" / "Dropped" articles that DON'T appear in the scan
# (i.e., articles in her tracker with no detected issues). These are the "clean" buckets she's already curated.
# We approximate: take the difference between Janata's counts and what the rollup already covers.
JANATA_RESOLVED_LABELS = ['No Issues Found', 'Verified Clean', 'Done', 'Dropped']
for label in JANATA_RESOLVED_LABELS:
    janata_n = janata_status_counts.get(label, 0)
    in_rollup = unified_counts.get(label, 0)
    extra = max(0, janata_n - in_rollup)
    if extra > 0:
        unified_counts[label] += extra

# Build list of items in fixed order matching Janata's enum
JANATA_ENUM = [
    ('No Issues Found', 'resolved'),
    ('Done', 'resolved'),
    ('Verified Clean', 'resolved'),
    ('Dropped', 'resolved'),
    ('Needs SME', 'remaining'),
    ('Needs Transcription', 'remaining'),
    ('Partially Verified', 'remaining'),
    ('Needs SME Review', 'remaining'),
    ('Not tracked', 'remaining'),
]
unified_items = [{'label': l, 'count': unified_counts.get(l, 0), 'group': g} for l, g in JANATA_ENUM if unified_counts.get(l, 0) > 0]
unified_total = sum(i['count'] for i in unified_items)

# --- HJ Analytics tab data (from worstArticles + freshness, plus a few derived lists) ---
# For the prototype, I'll generate realistic mock from the scan data: most-viewed and least-viewed articles
articles_by_views = sorted(
    [{'articleId': fs[0]['articleId'], 'articleTitle': fs[0]['articleTitle'], 'articleUrl': fs[0]['articleUrl'],
      'views': fs[0]['views'], 'productLine': fs[0]['productLine']}
     for aid, fs in articles_with_findings.items()],
    key=lambda x: x['views'], reverse=True
)
most_viewed = articles_by_views[:15]
least_viewed = [a for a in articles_by_views if a['views'] > 0][-15:][::-1]
zero_view = sum(1 for a in articles_by_views if a['views'] == 0)

# --- assemble data.json ---
data = {
    'meta': {
        'lastUpdated': date_str(TODAY),
        'updatedBy': 'Gabe Elliott',
        'dataSources': ['Helpjuice API', 'HJ Analytics Export', 'Smartsheet Tracker', 'Unified KB Scan']
    },
    'kbSize': existing['kbSize'],
    'freshness': existing['freshness'],
    'topCategories': existing['topCategories'],
    'worstArticles': existing['worstArticles'],
    'contentGaps': existing['contentGaps'],
    'teamOwnership': existing['teamOwnership'],
    'cleanupProgress': {
        'total': unified_total,
        'items': unified_items,
        'janataTrackerSize': existing['cleanupProgress']['total'],
        'scanDiscoveredArticles': len(article_rollup),
    },
    'smartsheetTracker': existing['smartsheetTracker'],
    'priorityThresholds': {
        'high': high_cut,
        'medium': med_cut,
        'note': 'Top 10% of articles by view count = High; next 30% = Medium; rest = Low. Tunable.'
    },
    'issuesOpen': issues_open,
    'issuesResolved': issues_resolved_recent,
    'kbAnalytics': {
        'mostViewed': most_viewed,
        'leastViewed': least_viewed,
        'zeroViewWithIssues': zero_view,
        'highViewLowReadThrough': existing['worstArticles'],  # reuse for prototype
    },
}

(HERE / 'data.json').write_text(json.dumps(data, indent=2, ensure_ascii=False))
(HERE / 'resolved_archive.json').write_text(json.dumps({
    'meta': {'lastUpdated': date_str(TODAY), 'note': 'Resolved findings older than 90 days.'},
    'issuesResolved': issues_resolved_archive,
}, indent=2, ensure_ascii=False))

print(f"Wrote data.json")
print(f"  issuesOpen: {len(issues_open)}")
print(f"  issuesResolved (recent): {len(issues_resolved_recent)}")
print(f"  resolved_archive.json: {len(issues_resolved_archive)} items")
print(f"  unified cleanupProgress total: {unified_total}")
print(f"  priority thresholds: high>={high_cut}, medium>={med_cut}")
