# Storyboard Repair Prompt

> You are repairing `storyboard.json` after validation failed. Read the validator errors, `lyrics.json`, `ideas.json` and the current storyboard.
>
> Fix only the reported problems. Do not rewrite valid scenes, lyrics or timestamps. Keep scene IDs stable where possible. Return the complete corrected `storyboard.json` as valid JSON only.
