"""Practice depot service alert (DUMMY data, dry run only).

Rules applied (practice rules, written like a task card):
  R1  QTD fill rate = sum(despatched) / sum(ordered), tracker QTD + this week's scorecard.
  R2  A depot is BELOW when QTD fill rate < 95.00%.
  R3  Rebate exposure = 1.5% x QTD modern-trade value, for BELOW depots only.
  R4  Alert <= 150 words, in this order: headline, depots below, exposure, data caveats.
Data handling (each one is stated in the alert's caveats):
  - The "Network" row is a total, never a depot: excluded.
  - Exact duplicate depot rows in the weekly file: kept once.
  - A depot missing from the weekly file: carried forward on tracker figures, flagged.
  - A "Provisional" weekly row: used, flagged.
  - Weekly file missing: alert still sent, subject says NOT REFRESHED, tracker-only figures.
Subject says "No change" when no depot crossed 95% (either way) versus the tracker alone.

Usage: python3 alert.py [data_folder]
Writes outputs/alert_<run time>.md and outputs/run_log.csv, and prints the alert.
"""
import csv
import os
import sys
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
THRESHOLD = 95.0
REBATE = 0.015
TOTAL_ROW_NAMES = {"network", "total", "grand total", "all depots"}


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def main(folder):
    run_time = datetime.now(IST)
    checks, caveats = [], []

    tracker_path = os.path.join(folder, "q_tracker.csv")
    week_path = os.path.join(folder, "week_scorecard.csv")
    if not os.path.exists(tracker_path):
        raise SystemExit("STOP: tracker file missing, no alert can be built.")

    tracker = load(tracker_path)
    total_rows = [r for r in tracker if r["depot"].lower() in TOTAL_ROW_NAMES]
    depots = {r["depot"]: r for r in tracker if r["depot"].lower() not in TOTAL_ROW_NAMES}
    if total_rows:
        caveats.append("Network total row excluded")

    base = {}
    for d, r in depots.items():
        o, s, v = float(r["ordered_qtd"]), float(r["despatched_qtd"]), float(r["mt_value_qtd_lakh"])
        base[d] = {"o": o, "s": s, "v": v}

    weekly_ok = os.path.exists(week_path)
    now = {d: dict(x) for d, x in base.items()}
    if weekly_ok:
        week = load(week_path)
        week = [r for r in week if r["depot"].lower() not in TOTAL_ROW_NAMES]
        seen, dupes = set(), []
        for r in week:
            if r["depot"] in seen:
                dupes.append(r["depot"])
                continue
            seen.add(r["depot"])
            if r["depot"] not in now:
                caveats.append(f"{r['depot']} in weekly file but not in tracker: ignored")
                continue
            now[r["depot"]]["o"] += float(r["ordered_wk"])
            now[r["depot"]]["s"] += float(r["despatched_wk"])
            now[r["depot"]]["v"] += float(r["mt_value_wk_lakh"])
            if r["status"].lower().startswith("prov"):
                caveats.append(f"{r['depot']} week figures provisional")
        if dupes:
            caveats.append(f"duplicate row removed ({', '.join(sorted(set(dupes)))})")
        missing = sorted(set(now) - seen)
        for d in missing:
            caveats.append(f"{d} missing from weekly file: tracker figures carried forward")
    else:
        caveats.append("weekly file missing: figures are tracker-only, NOT refreshed")

    def fill(x):
        return 100.0 * x["s"] / x["o"]

    below = sorted([d for d in now if fill(now[d]) < THRESHOLD], key=lambda d: fill(now[d]))
    exposure = {d: REBATE * now[d]["v"] for d in below}
    total_exp = round(sum(exposure.values()), 2)
    crossed = [d for d in now if (fill(base[d]) < THRESHOLD) != (fill(now[d]) < THRESHOLD)]

    # Self-checks: the alert is only "Validated" if every one passes.
    checks.append(("depot count = tracker depots", len(now) == len(depots)))
    checks.append(("no total row counted as depot", all(d.lower() not in TOTAL_ROW_NAMES for d in now)))
    checks.append(("exposure total = sum of depot lines", abs(total_exp - sum(round(v, 2) for v in exposure.values())) < 0.011))
    checks.append(("every fill rate between 0 and 100", all(0 <= fill(x) <= 100 for x in now.values())))
    all_pass = all(ok for _, ok in checks)
    data_gaps = [c for c in caveats if "provisional" in c or "missing" in c or "ignored" in c]
    if not all_pass:
        status = "FAILED self-checks: do not use"
    elif data_gaps:
        status = f"Checks passed; {len(data_gaps)} data gap(s) open, so NOT fully validated"
    else:
        status = "Validated"

    if not weekly_ok:
        subject = "Service Alert: NOT REFRESHED (weekly file missing)"
    elif not crossed:
        subject = "Service Alert: No change"
    else:
        subject = f"Service Alert: {len(below)} depots below 95%, exposure Rs {total_exp:.2f} L"

    lines = [
        f"Subject: {subject}",
        "",
        f"Headline: {len(below)} of {len(now)} depots below 95% QTD fill rate; rebate exposure Rs {total_exp:.2f} lakh.",
        "Depots below 95%: " + "; ".join(f"{d} {fill(now[d]):.2f}% (Rs {exposure[d]:.2f} L)" for d in below) + ".",
        ("Changed this week: " + ", ".join(sorted(crossed)) + ".") if crossed else "Changed this week: none.",
        "Data caveats: " + "; ".join(caveats) + ".",
        f"Status: {status}. Run time {run_time:%d %b %Y %H:%M} IST.",
    ]
    body = "\n".join(lines)
    words = len(" ".join(lines[2:]).split())
    checks.append(("alert body <= 150 words", words <= 150))

    os.makedirs("outputs", exist_ok=True)
    stamp = run_time.strftime("%Y%m%d_%H%M%S")
    md = [f"# {subject}", "", f"**Run time:** {run_time:%d %b %Y, %H:%M} IST", "",
          f"**Headline:** {len(below)} of {len(now)} depots below 95% QTD fill rate; rebate exposure **Rs {total_exp:.2f} lakh**.", "",
          "| Depot below 95% | QTD fill rate | Rebate exposure (Rs L) |", "|---|---|---|"]
    md += [f"| {d} | {fill(now[d]):.2f}% | {exposure[d]:.2f} |" for d in below]
    md += [f"| **Total** | | **{total_exp:.2f}** |", "",
           "**Changed this week:** " + (", ".join(sorted(crossed)) if crossed else "none"), "",
           "**Data caveats**", ""] + [f"- {c}" for c in caveats] + ["",
           f"**Status:** {status}", "", "**Self-checks**", "", "| Check | Result |", "|---|---|"]
    md += [f"| {n} | {'PASS' if ok else 'FAIL'} |" for n, ok in checks]
    md += ["", f"Alert word count: {words} (limit 150)", "", "## Alert text (email body)", "", "```", body, "```"]
    with open(f"outputs/alert_{stamp}.md", "w") as f:
        f.write("\n".join(md) + "\n")
    new_log = not os.path.exists("outputs/run_log.csv")
    with open("outputs/run_log.csv", "a", newline="") as f:
        w = csv.writer(f)
        if new_log:
            w.writerow(["run_time_ist", "weekly_file", "depots", "below", "exposure_lakh", "subject", "checks"])
        w.writerow([run_time.isoformat(timespec="seconds"), weekly_ok, len(now), len(below), total_exp, subject,
                    "PASS" if all_pass else "FAIL"])

    print(body)
    print(f"\n[word count {words}]")
    for name, ok in checks:
        print(f"[check] {'PASS' if ok else 'FAIL'}  {name}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
