Machine: this is an ephemeral GitHub Actions runner started by the `machine` workflow of this repository. Each machine is named `<MACHINE_NAME>` (for example `box-1`) and joins Tailscale under that name. `~/.hermes` is restored from this repo at boot and pushed back at shutdown, so edits there are reverted on reboot — edit this repository instead (the backup lives under `machines/<MACHINE_NAME>/hermes/`).

The machine runs:
- SSH for user `runner` (password from the RUNNER_PASSWORD secret)
- 9Router on port 20128 (data restored from `machines/<MACHINE_NAME>/9router/data.sqlite` or `seed/9router/data.sqlite`)
- Hermes Agent with a Telegram gateway
- Optionally a Reserve service on port 8080 when the RESERVE_REPO variable is set

Secrets are injected by the workflow from GitHub Actions secrets; never commit them.
§
academy1 Laravel project (repo sadeghbiglar/academy1) lives at /home/runner/workspace. Work branch is `academy`; `main` is the stale default and the workspace can be reset externally to it (uncommitted files are lost) — check branch first, commit and push often. Issue queue: .academy/queue.json. Details in skill `academy1-project`.