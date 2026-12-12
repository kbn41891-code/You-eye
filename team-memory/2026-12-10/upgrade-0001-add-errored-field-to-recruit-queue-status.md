# Code upgrade 1: Add 'errored' field to recruit queue status

| Field | Value |
|---|---|
| Record | upgrade-1 |
| Type | Code upgrade |
| Started | 2026-12-10T21:23:41Z |
| Active on | 2026-12-10 |
| Outcome | denied |
| File | team-memory/2026-12-10/upgrade-0001-add-errored-field-to-recruit-queue-status.md |

### Who took part

| Member | Role |
|---|---|
| gemini-3.5-flash | author (individual) |
| gemini-3.8-flash | peer reviewer |
| groq:openai/gpt-oss-120b | peer reviewer |
| Claude (checker, not a hive member) | final reviewer |

### Contents

1. Why and goal
2. The code change (diff)
3. Tests
4. Peer review by gemini-3.8-flash
5. Peer review by groq:openai/gpt-oss-120b
6. Why it was denied

## Why and goal

Why:
```
Indicates if an item failed to load or run scripts, meaning the current result is not representative of the model's performance.
```

Goal:
```
In status(), add an 'errored' field per item: true when its activation record has an 'error' and no tests ran (a load or script failure, so the result says nothing about the model). Add a new test file for it.
```

## The code change (diff)

```diff
diff --git a/hive/recruit_queue.py b/hive/recruit_queue.py
index 8c42d0b..187b485 100644
--- a/hive/recruit_queue.py
+++ b/hive/recruit_queue.py
@@ -21,7 +21,8 @@ def status() -> list[dict]:
         a = acts.get(it["repo"], {})
         return bool(a.get("strict")) and (not it.get("gguf") or a.get("gguf_repo") == f"kaggle-gguf:{it['gguf']}")
     return [{**it, "tested": tested(it),
-             "result": acts.get(it["repo"], {}).get("summary")} for it in json.loads(QUEUE.read_text())["items"]]
+             "result": (a := acts.get(it["repo"], {})).get("summary"),
+             "errored": bool(a.get("error")) and not a.get("summary")} for it in json.loads(QUEUE.read_text())["items"]]
 
 
 def base_models(repo: str) -> set[str]:
```

## Tests

Passed: False  (31.8 s)

```
...................s.................................................F
=================================== FAILURES ===================================
____________________ test_provider_logs_from_worker_thread _____________________

tmp_path = PosixPath('/tmp/pytest-of-root/pytest-91/test_provider_logs_from_worker0')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7f7876e0ee90>

    def test_provider_logs_from_worker_thread(tmp_path, monkeypatch):
        """Live bug: the answer was lost because the relay's ledger connection was used from a council thread."""
        from concurrent.futures import ThreadPoolExecutor
        from memory.ledger import Ledger
        monkeypatch.setattr(manus.time, "sleep", lambda s: None)
        path = tmp_path / "l.sqlite"
        monkeypatch.setattr("memory.ledger.default_ledger", lambda root=None: Ledger(path))
>       p = manus.ManusProvider("max", ledger=Ledger(path))  # made in this thread, like the relay does
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_manus.py:111: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
hive/manus.py:214: in __init__
    self.model, self.profile, self.m, self.use_ledger = f"manus/{profile}", profile, Manus(), bool(ledger)
                                                                                     ^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <hive.manus.Manus object at 0x7f7874f4d130>, state = None, ledger = None
transport = None

    def __init__(self, state: str | Path | None = None, ledger=None, transport=None):
        # The council calls members from worker threads; one lock keeps the state consistent across them.
>       self.db = sqlite3.connect(state or ROOT / ".memory" / "manus.sqlite", check_same_thread=False)
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       sqlite3.OperationalError: unable to open database file

hive/manus.py:72: OperationalError
=========================== short test summary info ============================
FAILED tests/test_manus.py::test_provider_logs_from_worker_thread - sqlite3.O...
!!!!!!!!!!!!!!!!!!!!!!!!!! stopping after 1 failures !!!!!!!!!!!!!!!!!!!!!!!!!!!
1 failed, 68 passed, 1 skipped in 30.80s
```

## Peer review by gemini-3.8-flash

```json
{
 "reviewer": "hive:gemini/gemini-3.8-flash",
 "verdict": "changes",
 "notes": "The logic in `hive/recruit_queue.py` is correct and concisely implemented using the walrus operator. However, the author completely missed the second part of the goal: \"Add a new test file for it.\" No test file was provided in the diff. The provided test failure in `hive/manus.py` appears to be an environment/infrastructure issue (sqlite3 error) unrelated to this specific change."
}
```

## Peer review by groq:openai/gpt-oss-120b

````json
{
 "reviewer": "hive:groq:openai/gpt-oss-120b",
 "verdict": "reject",
 "notes": "- **Logic of change** – The added `\"errored\"` field correctly follows the specification (true when an activation record contains an `\"error\"` and lacks a `\"summary\"`). The use of the walrus operator (`a := …`) is safe on the supported Python versions and does not alter existing behaviour for the `\"result\"` field.  \n\n- **Missing test** – The goal states “Add a new test file for it”, but no new test was added. The PR therefore does not verify the new behaviour.\n\n- **Test suite regression** – After the change the test suite fails in `tests/test_manus.py::test_provider_logs_from_worker_thread` with an `sqlite3.OperationalError` because `Manus.__init__` tries to open a SQLite file in `ROOT/.memory/manus.sqlite` where the `.memory` directory does not exist. This failure is unrelated to the `errored` field but prevents the whole suite from passing, so the PR cannot be merged in its current state.\n\n- **Root cause** – The `Manus` class does not ensure that the parent directory for the database file exists before calling `sqlite3.connect`. This omission surfaces when the test suite imports modules that indirectly instantiate `Manus` (e.g., through the provider‑logs test).  \n\n- **Suggested fix** – Make `Manus.__init__` create the parent directory if it is missing. This is a minimal, safe change that restores the test suite without affecting other functionality.\n\n- **Small improvement** – The comprehension in `status()` can be slightly cleaned up for readability, but it is not a functional issue.\n\n---\n\n### Improved proposal\n\n**File: hive/recruit_queue.py** (only the `status` function needs a tiny readability tweak)\n\n```diff\n@@\n-    return [{**it, \"tested\": tested(it),\n-             \"result\": acts.get(it[\"repo\"], {}).get(\"summary\")} for it in json.loads(QUEUE.read_text())[\"items\"]]\n+    # Build a status dict for each queued item, adding:\n+    #   * \"tested\"   – whether a strict activation (or matching gguf) exists,\n+    #   * \"result\"   – the activation summary (if any),\n+    #   * \"errored\"  – true when the activation has an \"error\" and no summary.\n+    return [\n+        {\n+            **it,\n+            \"tested\": tested(it),\n+            \"result\": (a := acts.get(it[\"repo\"], {})).get(\"summary\"),\n+            \"errored\": bool(a.get(\"error\")) and not a.get(\"summary\"),\n+        }\n+        for it in json.loads(QUEUE.read_text())[\"items\"]\n+    ]\n```\n\n**File: hive/manus.py** – ensure the `.memory` directory exists before opening the SQLite DB.\n\n```diff\n@@\n-        self.db = sqlite3.connect(state or ROOT / \".memory\" / \"manus.sqlite\", check_same_thread=False)\n+        # Ensure the directory for the on‑disk SQLite database exists.\n+        db_path = Path(state or ROOT / \".memory\" / \"manus.sqlite\")\n+        db_path.parent.mkdir(parents=True, exist_ok=True)\n+        self.db = sqlite3.connect(db_path, check_same_thread=False)\n```\n\n**Add tests** – create `tests/test_recruit_queue_status_errored.py` (example outline):\n\n```python\nimport json\nfrom pathlib import Path\nimport "
}
````

## Why it was denied

```
Peer reviewers were right: no test was added, and the rule 'error and no summary' never fires because failed activations always record a summary (e.g. FLUX.2-klein's first run: summary 'load or run failed: ...'). Correct rule: an 'error' key and an empty 'tests' list. The staging test failure itself was the stager's fault (missing .memory folder, now fixed), not the author's.
```
