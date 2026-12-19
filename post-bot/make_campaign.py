"""52-day campaign: one calculator post and one activity post per day, every calculator used once.

Day N:  calculator post for calculator N (all 52, one per day)
        activity post (question) N
        the answer to the activity from day N-1 (day 1 has none)

Writes to output/campaign/:
  day_01_calculator.png, day_01_activity.png, day_01_activity_answer_of_previous.png ...
  schedule.csv   day, date, each image file, and the caption for each post
  campaign.zip   everything in one download

Usage:  python make_campaign.py                  (starts tomorrow)
        python make_campaign.py --start 2027-01-01
"""
import argparse
import csv
import datetime
import shutil
from pathlib import Path

import post_bot as pb

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output" / "campaign"
DAYS = 52


def unique_calculators():
    """First example row for each calculator name, in the order they appear in calculators.csv."""
    seen, picks = set(), []
    for i, row in enumerate(pb.calc_rows()):
        if row["name"] not in seen:
            seen.add(row["name"])
            picks.append(i)
    return picks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=None, help="first day, YYYY-MM-DD (default: tomorrow)")
    a = ap.parse_args()
    start = datetime.date.fromisoformat(a.start) if a.start else datetime.date.today() + datetime.timedelta(days=1)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    calcs = unique_calculators()
    if len(calcs) < DAYS:
        raise SystemExit(f"only {len(calcs)} unique calculators; need {DAYS}")
    rows_out = []
    for d in range(1, DAYS + 1):
        day_date = start + datetime.timedelta(days=d - 1)
        tag = f"day_{d:02d}"
        # calculator post for this day
        img, cap = pb.make_site_style("calc", calcs[d - 1])
        c_file = f"{tag}_calculator.png"
        img.save(OUT / c_file, optimize=True)
        # activity question for this day
        img, a_cap = pb.make_site_style("activity", d - 1)
        a_file = f"{tag}_activity.png"
        img.save(OUT / a_file, optimize=True)
        # answer to yesterday's activity
        ans_file, ans_cap = "", ""
        if d > 1:
            img, ans_cap = pb.make_site_style("activity_answer", d - 2)
            ans_file = f"{tag}_activity_answer_of_yesterday.png"
            img.save(OUT / ans_file, optimize=True)
        rows_out.append({"day": d, "date": day_date.isoformat(),
                         "calculator_image": c_file, "calculator_caption": cap,
                         "activity_image": a_file, "activity_caption": a_cap,
                         "answer_image_for_today": ans_file, "answer_caption": ans_cap})
        print(f"day {d:2d} {day_date}: {c_file}, {a_file}", flush=True)
    with open(OUT / "schedule.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)
    zip_base = OUT.parent / "campaign"
    shutil.make_archive(str(zip_base), "zip", OUT)
    print(f"done: {DAYS} days, {len(list(OUT.glob('*.png')))} images. Zip: {zip_base}.zip")


if __name__ == "__main__":
    main()
