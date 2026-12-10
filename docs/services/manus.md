# Manus (creator's account, linked to a card)

Code: `hive/manus.py`. Tests: `tests/test_manus.py`.

## What the code enforces
- **Endpoints:** only 5 can be called (credits, usage list, create task, task detail, task messages). There's no route to billing or purchases.
- **Profile:** always `lite`, the cheapest.
- **Free credits only:**
  - A task starts only when at least 150 free credits are left. Free means the daily refresh, sign-up grants or events.
  - The hive's own cap is 300 credits per day.
  - Paid credits are never counted as room to spend.
- **Purchase tripwire:** if purchased credits go up, everything locks until the creator runs `python -m hive.manus unlock`.
- **Ledger:** every task, refusal and lock is recorded.
- **Key:** it's held in the cloud environment's vault and added by the network proxy. It is never in the repo or in chat.

## What only the creator can do (Manus web app → Settings → Billing / Usage)
1. Turn **auto top-up / auto-recharge OFF**.
2. Ideally keep **no add-on credit packs** on the account. Manus spends credits in this order: event, daily, monthly, add-on, free. One task larger than the free credits left could dip into purchased credits. It can never buy new ones.

## Commands
- `python -m hive.manus credits` shows the balance (no cost).
- `python -m hive.manus run "..."` runs one guarded task.
- `python -m hive.manus unlock` is for the creator only, after checking billing.
