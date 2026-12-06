HUMPY CALCULATOR — DAILY AD AGENT

Included files
- main.py: original video-ad generator with a safer unique-calculator rotation.
- config.json: your supplied brand, language, voice, audio and quality settings.
- calculators.csv: your original calculator inventory (kept unchanged).
- .github/workflows/daily-ad.yml: your supplied workflow schedule and delivery steps.

WHAT CHANGED
The CSV has 76 data rows but only 52 distinct calculator names. Duplicate rows are alternate sample inputs for the same calculator. main.py now selects one first-occurrence row per unique calculator and uses posts_log.csv to skip names already advertised. After all 52 unique calculators are logged, it starts a new cycle. Manual FORCE_INDEX uses the unique-calculator order.

SCHEDULE
The workflow remains 15 13 * * * UTC = 6:15 PM Pakistan time (UTC+5). It was not changed.

GITHUB SETUP
1. Back up your repository before replacing files.
2. Replace main.py and config.json in the repository root.
3. Keep your existing calculators.csv, or replace it with the included unchanged copy.
4. Put daily-ad.yml in .github/workflows/ (keep the filename if you already use another workflow filename; do not create duplicate scheduled workflows).
5. Keep GEMINI_API_KEY, TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in GitHub Actions Secrets. Never paste secret values into files or chat.
6. Run workflow_dispatch once with a test index (0 through 51), then inspect the video, caption and report before relying on the schedule.

IMPORTANT
This package was prepared locally; no changes were pushed to GitHub. Your existing posts_log.csv was not supplied, so the first automatic choice depends on the log already present in your repository. The inventory URLs currently point to category pages, not distinct calculator-specific pages; no individual URLs were invented.
