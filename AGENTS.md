# StemLab build rules

- Continue PR #3 on `pendulum-leans-build`. Never push to main, open a replacement PR or merge.
- Treat `builds/pendulum/lyrics.json` as immutable Suno timing. Never edit it or run WhisperX over it. Use `scene_lines.json` for the shot mapping.
- Keep the picture at 30 fps for 6,780 frames through 226 seconds. Preserve the black finish and audio fade.
- Before any installation, print `python -m app.registry plan <ids>` and its output and restrict installs to approved free tools in isolated environments.
- Local animatic rendering is approved. Do not render video inside the repository or on paid services.
- Never commit WAV files, stems, sprite sheets, Blender files, renders or credentials.
- Run `python -m unittest discover -s tests -v`. Paste actual output, report failures and label unrun checks BLOCKED with reasons.
