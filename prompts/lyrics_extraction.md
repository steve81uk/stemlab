# Lyrics Extraction Prompt

Use this prompt with a code-capable agent implementing the transcription stage.

> Read `schemas/lyrics.schema.json`. Process the provided `vocals.wav` using WhisperX with word-level forced alignment. If authoritative lyrics are supplied, use stable-ts forced alignment instead of transcription.
>
> Produce `lyrics.json` only. Do not paraphrase, translate, correct or invent lyrics. Preserve the supplied text exactly when it exists. Attach start and end times to every word in seconds. Set `score` from the aligner confidence, or `1.0` only when an authoritative transcript is aligned exactly.
>
> Group words into natural sung lines. Each line ID must match `^L[0-9]{3,}$`. Line start and end must match its first and last word. Detect coarse sections from repetition, energy or user tags and list them in `sections`.
>
> If a word cannot be aligned, keep it with `score` below `0.5` and flag uncertainty rather than deleting it. Return valid JSON only.
