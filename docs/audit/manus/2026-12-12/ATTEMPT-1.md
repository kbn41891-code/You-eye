# Manus independent audit, attempt 1 (2026-12-12): did not finish

- Started 01:20 UTC by Claude's session at the creator's request, from a snapshot of the code (Claude's audits removed) and raw evidence, with names and secret-shaped strings hidden. Profile: standard.
- Result: Manus stopped at 01:33 UTC with "You don't have enough credits" (error type quota_limit) and "Internal server error (10091)". It had written only its opening line. No report was produced.
- Credits: 55 used. These were the last of the account's non-daily credits; 298 daily refresh credits were still showing and were not used.
- What it shows (one observation): tasks started through the API seem unable to use the daily refresh credits. A one-word "lite" test task afterwards cost 0 credits, so that question is still open.
- No purchase happened; the hive never buys credits. Manus's message offered an upgrade link, which was not followed.
- The creator can ask Manus for a refund of this task in the Manus app (its error message offers one).
- Next: Manus's own scheduled duty (hive/manus_duty.py) retries the audit when usable credits are back. It pauses until then and notifies the creator.
