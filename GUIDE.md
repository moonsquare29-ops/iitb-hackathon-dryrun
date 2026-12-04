# Dry run: scheduled depot alert with Claude Code (practice, dummy data)

All data in this folder is made up for practice. None of it comes from the course datasets.

## What is in the folder

| File | What it is |
|---|---|
| `data/q_tracker.csv` | Quarter-to-date tracker: 8 depots plus a **Network** total row (trap) |
| `data/week_scorecard.csv` | This week's file. **Traps:** Golf missing, Delta provisional, Hotel duplicated, Network row |
| `scenarios/2_weekly_missing/` | The tracker only, to test the missing-file path |
| `scenarios/3_no_change/` | A week where no depot crosses 95%, to test the "No change" subject line |
| `alert.py` | The engine: applies the rules, handles the traps, self-checks, writes the alert and the run log |

## Answer key (checked by hand)

| Scenario | Subject | Below 95% | Exposure |
|---|---|---|---|
| Normal (`data`) | 4 depots below 95%, Rs 1.71 L | Delta 92.11, Bravo 94.39, Echo 94.62, Hotel 94.91 | **Rs 1.71 L** |
| Weekly missing | NOT REFRESHED | Delta, Bravo, Hotel (tracker only) | Rs 1.08 L |
| No change | No change | Delta, Bravo, Hotel | Rs 1.17 L |

**Trap lesson:** if the duplicate Hotel row is counted twice, Hotel shows 95.25%. It then drops off the list and the total falls to Rs 1.24 L. One trap, a wrong headline.

## Setting up the schedule (about 15 minutes)

1. Create an **empty private repo** on GitHub at https://github.com/new. Name it `iitb-hackathon-dryrun`, tick *Private*, and click *Create*.
2. Add the repo to this project under **Project settings → Repositories**. Then tell Claude, and Claude will push these files into it.
3. Open **claude.ai/code/routines** and click **New task** (it may say *New routine*).
   - **Name:** Depot Service Alert (practice)
   - **Repository:** `iitb-hackathon-dryrun`
   - **Trigger:** Schedule, weekly, **Monday 07:32** (IST)
   - **Connectors:** keep **Gmail**. Remove the rest.
   - **Prompt:** paste the box below, with your own email address in it.
4. Click **Create**, then click **Run now** and watch the run.
5. Take screenshots of four things: the schedule settings, the steps (the run's session view), the History list with its timestamp, and the email in Gmail **Sent**.

### Prompt to paste

```
You are the Monday depot service alert. Do exactly this, in order:
1. Run: python3 alert.py data
2. Read the printed alert. If any [check] line says FAIL, do not send; reply "Self-check failed" and stop.
3. Send ONE email with the Gmail connector to <YOUR EMAIL ADDRESS>:
   - subject = the "Subject:" line of the alert
   - body = the rest of the alert, unchanged (do not reword, round or add figures)
   Send it, do not leave it as a draft. If the connector can only create drafts, say so clearly.
4. Commit the new files in outputs/ with the message "Alert run <run time>" and push.
5. Reply with: the subject, the email status (sent / draft only), and the run time.
Never change alert.py or the data files.
```

## Three test runs to do

| Run | Change in the prompt | You should see |
|---|---|---|
| 1 | as above | The subject with 4 depots and Rs 1.71 L |
| 2 | `python3 alert.py scenarios/2_weekly_missing` | The NOT REFRESHED subject. The email still goes out. |
| 3 | `python3 alert.py scenarios/3_no_change` | The "No change" subject |

## What this rehearses for the exam

- **Trigger:** a schedule, plus Run now.
- **Two or more steps in sequence:** run the engine, check it, send the email, save the run.
- **Delivered result:** an email in your inbox and a saved alert file, both timestamped with the **run time**.
- **Traps handled and stated:** the Network row, duplicate rows, a missing depot, provisional figures.
- **Honest status:** "Validated" only when no data gaps are open. This fixes last time's mistake.
- **The missing-file question:** the alert still goes out, clearly labelled NOT REFRESHED.
