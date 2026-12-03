# EMI Intelligence Weekly

A deploy-ready GitHub Pages project that collects and ranks weekly EMI intelligence in four tracks:

1. EMI materials
2. Manufacturer product launches
3. End applications
4. Industry trends

The public site has two tabs only: **Weekly Digest** and **Archive**. A scheduled GitHub Actions workflow refreshes the site every Monday at **08:30 Asia/Shanghai** (00:30 UTC), commits the generated archive, and deploys `docs/` to GitHub Pages.

## 1. Deploy in about 5 minutes

1. Create an empty GitHub repository, for example `emi-intelligence`.
2. Upload the **contents** of this package to the repository root.
3. Open **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, then save.
4. Open **Settings → Pages → Build and deployment → Source**, choose **GitHub Actions**.
5. Open **Actions → EMI Weekly Intelligence → Run workflow** to create the first digest immediately.
6. After the run finishes, the site URL is normally `https://<username>.github.io/<repository>/`.

No API key is required. Collection uses configurable RSS endpoints, including Google News RSS searches, then preserves the original publisher URL when available.

## 2. Weekly operating model

- Schedule: Monday 08:30 Shanghai time (`30 0 * * 1` in UTC).
- Lookback: 10 days, configurable in `config/settings.yml`.
- Output: up to 20 ranked items per weekly issue.
- Archive: one JSON record per issue under `data/issues/`; the site is rebuilt from all issues.
- Manual update: Actions → EMI Weekly Intelligence → Run workflow.
- Duplicate control: normalized URL and title similarity across current and previous issues.

## 3. Editorial logic

Each candidate receives a transparent score based on:

- source priority;
- recency;
- technical specificity (material, frequency, shielding effectiveness, conductivity, product grade, standard, etc.);
- product-launch signals;
- relevance to the four defined tracks.

Items are automatically summarized from feed metadata. Because RSS snippets can be incomplete, the site labels the content as an automated digest and keeps the source link for verification. Review the first few runs and tune keywords/source weights before using the digest for formal technical decisions.

## 4. Customize

Edit `config/settings.yml`:

- `max_items`: weekly total;
- `lookback_days`: collection window;
- `queries`: Google News RSS searches;
- `direct_feeds`: additional RSS/Atom feeds;
- `include_keywords` / `exclude_keywords`;
- category keyword rules and source weights.

Useful supplier families to add or monitor include 3M, Henkel, Parker Chomerics, Laird Performance Materials, PPG, TDK, Würth Elektronik, Kitagawa, Schaffner, TE Connectivity, Rogers, Tokin/KEMET, Panasonic Industry, and Tech-Etch. End-use watch areas include EV/HEV, charging, automotive radar, data centers/AI servers, 5G/6G, consumer electronics, medical devices, aerospace/defense, robotics, and industrial power electronics.

## 5. Local validation

```bash
python -m pip install -r requirements.txt
python scripts/collect.py --dry-run
python scripts/collect.py
python -m http.server 8000 --directory docs
```

Open `http://localhost:8000`.

## 6. Files

- `scripts/collect.py`: collection, normalization, classification, scoring, archive, and site-data generation.
- `config/settings.yml`: editorial configuration.
- `data/issues/`: durable weekly issue records.
- `docs/`: GitHub Pages site.
- `.github/workflows/weekly.yml`: schedule, commit, and Pages deployment.

## 7. Known limitations

- Google News RSS availability and publisher metadata can change.
- Some publishers truncate summaries or block article-page retrieval; this project does not bypass access controls.
- Automated category assignment is keyword-based. Validate high-impact claims against the linked original source.
- GitHub cron may start several minutes late during busy periods.
