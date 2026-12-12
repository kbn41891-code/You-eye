# Work task 17: One-page guide to the phone app and widget for the creator

| Field | Value |
|---|---|
| Record | work-17 |
| Type | Work task |
| Started | 2026-12-12T06:11:50Z |
| Active on | 2026-12-12 |
| Outcome | approved (final version by groq:openai/gpt-oss-120b) |
| File | team-memory/2026-12-12/work-0017-one-page-guide-to-the-phone-app-and-widget-for-t.md |

### Who took part

| Member | Role |
|---|---|
| the work feeder (hive) | asked for this task |
| gemini-3.1-flash-lite | worker (individual) |
| gemini-3.1-flash-lite | author (individual) |
| gemini-3.1-flash-lite-preview | peer reviewer |
| gemini-3.8-flash | peer reviewer |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b:free | checker |
| groq:openai/gpt-oss-120b | checker |
| gemini-3-flash-preview | open_floor |
| groq:openai/gpt-oss-120b | wrote the final version |

### Contents

1. The task
2. Review chain (who checks whom)
3. The work (by gemini-3.1-flash-lite, round 1)
4. Review by gemini-3.1-flash-lite-preview (peer reviewer, round 1): approve
5. Review by gemini-3.8-flash (peer reviewer, round 1): approve
6. Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (checker, round 1): error
7. Review by groq:openai/gpt-oss-120b (checker, round 1): approve
8. Review by gemini-3-flash-preview (open_floor, round 1): approve
9. Final version (by groq:openai/gpt-oss-120b)
10. Timeline

## The task

Division: writing  |  Priority: 5  |  Added by: the work feeder (hive)

```
Plain language for a phone user: what the four coloured bubbles mean, what each key does (talk, camera, photo, voice), how to approve, deny or send back work, and what to do if something looks wrong. Short sentences, no jargon.
```

## Review chain (who checks whom)

```json
{
 "division": "writing",
 "author": "gemini-3.1-flash-lite",
 "peers": [
  "gemini-3.1-flash-lite-preview",
  "gemini-3.8-flash"
 ],
 "checkers": [
  "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free",
  "groq:openai/gpt-oss-120b"
 ],
 "open_floor": "gemini-3-flash-preview",
 "automatic": null,
 "final": "claude"
}
```

## The work (by gemini-3.1-flash-lite, round 1)

```
### Hive Project Guide: App & Widget Basics

This guide explains how to use your hive dashboard to manage project tasks.

#### The Four Coloured Bubbles
These show the status of your tasks at a glance:
*   **Blue (New):** Tasks waiting for your attention.
*   **Yellow (In Progress):** Tasks currently being worked on by hive members.
*   **Green (Approved):** Tasks that have passed review and are ready.
*   **Red (Denied/Needs Work):** Tasks that failed review or need changes.

#### Using the Keys
Use these icons to interact with your media and tasks:
*   **Talk:** Opens a chat window to discuss a task with your team.
*   **Camera:** Opens your phone’s camera to capture live images or video for the project.
*   **Photo:** Opens your phone’s gallery to upload existing files.
*   **Voice:** Records a quick audio note or memo for the hive.

#### Reviewing Work
When a piece of work appears in your queue:
1.  **To Approve:** Tap the **Checkmark** icon. This marks the work as finished and moves it to the archive.
2.  **To Deny:** Tap the **X** icon. This rejects the work. You will be prompted to leave a note explaining why.
3.  **To Send Back:** Tap the **Arrow** icon. Use this if the work is almost there but needs small tweaks or corrections. 

#### If Something Looks Wrong
If you see content that doesn’t meet project standards or appears broken:
*   **Do not approve it.**
*   Tap the **Flag** icon on the task.
*   Type a brief explanation of what is wrong.
*   The system will alert the hive lead to step in and fix the issue.

***

**Need more help?** Use the **Talk** key to ping the hive lead at any time.
```

## Review by gemini-3.1-flash-lite-preview (peer reviewer, round 1): approve

```
The guide is clear, follows the plain language requirements, and covers all requested sections accurately. It maintains a professional yet accessible tone throughout. No corrections are necessary.
```

## Review by gemini-3.8-flash (peer reviewer, round 1): approve

```
The guide covers every required element: the four coloured bubbles, all four keys, how to review work (approve, deny, send back), and how to report issues. It maintains short sentences and avoids jargon. 

A minor enhancement is provided below to explicitly mention the widget on your home screen alongside the app.
```

## Review by openrouter:nvidia/nemotron-3-ultra-550b-a55b:free (checker, round 1): error

```
ProviderError: openrouter: HTTP 429: b'{"error":{"message":"Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source=api&
```

## Review by groq:openai/gpt-oss-120b (checker, round 1): approve

```
The guide covers all required points in plain language with short sentences and no jargon. It explains the four coloured bubbles, each key’s function, how to approve/deny/send back work, and steps to take if something looks wrong. Minor wording tweaks could make it slightly more concise, but the submission already meets the task specifications.
```

## Review by gemini-3-flash-preview (open_floor, round 1): approve

```
The content is accurate, complete, and follows all instructions. The language is plain, sentences are short, and it avoids jargon. It correctly identifies the four colors, the four action keys, and the review process.
```

## Final version (by groq:openai/gpt-oss-120b)

```
### Creator Guide – Phone App & Widget

**Four coloured bubbles**  
- **Blue:** New tasks waiting.  
- **Yellow:** Tasks in progress.  
- **Green:** Approved (done).  
- **Red:** Needs changes or was denied.

**Action keys**  
- **Talk:** Open chat with hive members.  
- **Camera:** Take a photo or video.  
- **Photo:** Choose an image or file from your gallery.  
- **Voice:** Hold to record a voice message.

**Reviewing work**  
- **Approve:** Tap the green check‑mark.  
- **Send back:** Tap the yellow arrow, add a short note, then send.  
- **Deny:** Tap the red X.

**If something looks wrong**  
1. Do not approve.  
2. Tap the flag icon.  
3. Write a brief description of the problem.  
4. Submit – a hive lead will handle it.
```

## Timeline

- 2026-12-12T10:06:26Z: run state=awaiting_approval
- 2026-12-12T17:43:57Z: decide by=creator approved=True
