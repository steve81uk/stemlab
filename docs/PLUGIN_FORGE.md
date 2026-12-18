# Plugin Forge

StemLab can plan and install tools from `registry/tools.yaml`, but never silently.

```bash
python -m app.registry doctor              # what is installed
python -m app.registry plan whisperx       # show exactly what would run
python -m app.registry install whisperx    # dry run
python -m app.registry install whisperx --approve
python -m app.registry verify              # check repos, archived state, licence, candidates for backlog names
```

## Guardrails

1. Only ids in the registry can be planned. Package names must match a strict pattern and run without a shell.
2. Installs are dry runs unless `--approve` is passed by a human.
3. `flag` marks licence or safety review: GPL, AGPL, model licences, company licences.
4. `consent: required` marks voice cloning tools; do not use them on a voice without permission.
5. Registry entries are candidates until `verify` has been run and a human sets `status: approved`.
6. Agents may read the registry and propose entries. They may not approve or install.
