# Manus (creator's account, linked to a card)

Code: `hive/manus.py`. Tests: `tests/test_manus.py`.

## What the code enforces
- **Endpoints:** only 5 can be called (credits, usage list, create task, task detail, task messages). There's no route to billing or purchases.
- **Seat:** Manus is a **senior** member. It joins only think-tank questions, the top tier, and its view carries the most weight in the final answer. It answers once and doesn't spend a task on every debate round. It runs the `max` version; `lite`, `standard` and `max` are allowed.
- **Credits:** every credit already in the account may be used, down to zero (the creator's choice), but paced. Each day's share is today's daily refresh plus an even share of the rest until the billing period ends. That keeps Manus in regular use instead of burning it in one go.
- **Purchase tripwire:** if purchased credits go up, everything locks until the creator runs `python -m hive.manus unlock`.
- **Ledger:** every task, refusal and lock is recorded.
- **Key:** it's held in the cloud environment's vault and added by the network proxy. It is never in the repo or in chat.

## What only the creator can do (the guard can't reach these) (Manus web app → Settings → Billing / Usage)
1. Turn **auto top-up / auto-recharge OFF**.
2. Ideally keep **no add-on credit packs** on the account. Manus spends credits in this order: event, daily, monthly, add-on, free. One task larger than the free credits left could dip into purchased credits. It can never buy new ones.

## Commands
- `python -m hive.manus credits` shows the balance (no cost).
- `python -m hive.manus run "..."` runs one guarded task.
- `python -m hive.manus unlock` is for the creator only, after checking billing.
