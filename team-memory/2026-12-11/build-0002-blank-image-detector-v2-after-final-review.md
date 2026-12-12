# Team build (two teams, one task) 2: Blank-image detector v2 (after final review)

| Field | Value |
|---|---|
| Record | build-2 |
| Type | Team build (two teams, one task) |
| Started | 2026-12-11T03:52:34Z |
| Active on | 2026-12-11 |
| Outcome | aborted |
| File | team-memory/2026-12-11/build-0002-blank-image-detector-v2-after-final-review.md |

### Who took part

| Member | Role |
|---|---|
| openrouter:nvidia/nemotron-3-ultra-550b-a55b:free | team A (forward) member |
| groq:openai/gpt-oss-120b | team A (forward) member |
| openrouter:nvidia/nemotron-3.5-super-vl:free | team B (backward) member |
| groq:qwen/qwen3.8-27b | team B (backward) member |
| gemini-3.5-flash | integration council |
| gemini-3.8-flash | integration council |

### Contents

1. The task

## The task

```
Image models are graded by whether CLIP recognises their pictures. A model that returns all-black or empty pictures (Z-Image did) should be caught before grading, and any saved picture should be checkable from the command line. Read-only: never change the image files.
```

Requirements:
- image_stats(path) returns a dict with exactly these keys: width, height, mode, mean, std, unique_colors, dark_fraction, bright_fraction, content_fraction, readable, error.
- mean and std are of the luminance (PIL convert('L'), 0-255); transparent images are judged on their RGB content. Stats may be computed on a copy downscaled so its longest side is at most 512 px.
- unique_colors counts distinct RGB colours (capped at 4096); dark_fraction is the share of pixels with luminance < 16; bright_fraction the share > 239.
- image_stats never raises, whatever it is given (str, Path, None, a number, any object, a folder): for a missing, unreadable or invalid input readable is False, error is a short message and every number (and width, height, mode) is None.
- judge_image(path, *, min_side=64) returns {'path': str(path), 'ok': bool, 'problems': [codes]} (path is always a str, so the result is JSON-serialisable) with codes in this order where they apply: 'unreadable' (alone), 'too_small' (shorter side < min_side), then one of 'all_black' (mean < 8 and std < 4), 'all_white' (mean > 247 and std < 4), 'flat' (std < 3 otherwise) - except that a picture with REAL CONTENT (requirement 6) is never all_black, all_white or flat.
- REAL CONTENT: content_fraction is the share of pixels whose luminance differs from the image's median luminance by at least 48; a picture has real content when content_fraction >= 0.001 (0.1%). image_stats returns 'content_fraction' (0-1, None when unreadable). Ten stray bright pixels in a 512x512 black picture are NOT real content; a flat grey picture has none.
- judge_images(paths, *, min_side=64) returns {'verdict': 'ok'|'suspect'|'failed', 'images': [judge_image results], 'bad': count with problems, 'summary': one-line text}. verdict: ok when none are bad, failed when all are bad or the list is empty, suspect otherwise.
- python -m hive.imagejudge FILE... prints the judge_images result as JSON and exits 1 when the verdict is failed, else 0.
- Standard library, PIL and numpy only. Files are opened read-only and never changed.
