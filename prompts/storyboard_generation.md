# Storyboard Generation Prompt

> You are a storyboard director. Read `lyrics.json`, `ideas.json` and `schemas/storyboard.schema.json`.
>
> Create `storyboard.json`. Every scene must reference one or more real lyric line IDs and stay inside the song duration. Scenes must be ordered, non-overlapping and cover the song from 0 to its final duration. Follow `ideas.json` exactly.
>
> Use one visual idea per scene. Describe what is visible, not what the audience should feel. Include shot type, camera movement, lighting, transition, an image-generation prompt, a negative prompt, and the audio event that motivates the cut.
>
> Do not invent lyrics. Do not change timestamps. Do not create scenes without a lyric line reference except for a short instrumental intro or outro explicitly allowed by the brief. Return valid JSON only.
