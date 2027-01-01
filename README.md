# markus-jupyter-extension

A JupyterLab extension to support integration with [MarkUs](https://github.com/MarkUsProject/Markus).

The extension adds a **Submit to MarkUs** button to the notebook toolbar. When clicked, it asks MarkUs to fetch the currently open notebook from JupyterHub/Jupyter Server and submit it to the correct MarkUs assignment.

## Overview

When the button is clicked, the extension:

1. Saves the notebook.
2. Reads the MarkUs server URL from the extension's [settings](#markus-server-url) and checks it against the [trusted MarkUs origins](#trusted-markus-origins).
3. Fetches the user's MarkUs courses and asks them to choose one, then fetches that course's Jupyter-enabled assignments and asks them to choose one.
4. Shows a confirmation dialog with the notebook, MarkUs URL, username, course, and assignment.
5. Sends the submission request to MarkUs.

The extension talks to these MarkUs endpoints, all relative to the configured MarkUs URL:

```text
POST /jupyter/authenticate
GET  /jupyter/courses
GET  /jupyter/assignments?course_id=<id>
POST /jupyter/submit
```

MarkUs then uses the Jupyter token and notebook path to fetch the file from JupyterHub/Jupyter Server and store it as a submitted file.

## Requirements

This extension requires:

- Python 3.10+
- JupyterLab 4, running under JupyterHub
- A running MarkUs instance with the Jupyter submission endpoint enabled
- A MarkUs user whose user name matches the JupyterHub username, enrolled in a course with at least one assignment that accepts Jupyter/API submissions

## Installation

This extension is available as a Python package. Install it into the same environment as JupyterLab:

```bash
pip install markus-jupyter-extension
```

JupyterLab finds the extension automatically; there is no separate enable step. Restart any running Jupyter servers, then set the [MarkUs server URL](#markus-server-url) and [trusted MarkUs origins](#trusted-markus-origins) for your deployment.

Ensure that the MarkUs instance is configured to accept requests from your JupyterHub (see [MarkUs Jupyter settings](#markus-jupyter-settings)).

### Upgrading from 0.x

Version 1.0.0 replaces the classic Jupyter Notebook extension with this JupyterLab extension. Classic Notebook 6 is no longer supported; to keep using it, pin `markus-jupyter-extension<1`.

If you ran the `jupyter nbextension install` and `jupyter nbextension enable` commands for 0.x, undo them _before_ upgrading:

```bash
jupyter nbextension disable --py --user markus-jupyter-extension
jupyter nbextension uninstall --py --user markus-jupyter-extension
```

`markus-api-key.txt` files and the `"markus"` notebook metadata are no longer used. Students choose the course and assignment when they submit instead.

## Install the extension for development

Development also requires:

- [uv](https://docs.astral.sh/uv/) for managing the Python environment
- Node.js and [pnpm](https://pnpm.io/) for building the JavaScript/TypeScript source

First clone this repository:

```bash
git clone https://github.com/MarkUsProject/markus-jupyter-extension.git
cd markus-jupyter-extension
```

Install the JavaScript dependencies:

```bash
pnpm install
```

Then sync the Python environment (this pulls in JupyterLab, JupyterHub, and the build tooling, declared as a `dev` dependency group, which `uv sync` includes by default):

```bash
uv sync
```

Build the extension:

```bash
pnpm run build
```

If you are actively developing the TypeScript source, you can watch and recompile it on save in one terminal:

```bash
pnpm run watch
```

Note that `pnpm run watch` only recompiles `lib/`; it does not re-run the webpack/rspack bundling step, so after a source change you still need to re-run `pnpm run build` before the browser will see it.

Next, tell JupyterLab where to find the built extension. This only needs to be done once per fresh `uv sync`/virtual environment:

```bash
uv run jupyter-builder develop . --overwrite
```

> **Windows note:** this command creates a symlink, which requires either [Developer Mode](https://learn.microsoft.com/en-us/windows/apps/get-started/enable-your-device-for-development) to be enabled or an elevated (admin) shell. Without either, it fails with an `OSError` about symlink permissions. If you can't enable Developer Mode, use the underlying function directly with `symlink=False` (copies the files instead of linking them — you'll need to re-run it after every rebuild since it won't pick up changes automatically):
>
> ```bash
> uv run python -c "from jupyter_builder.federated_extensions import develop_labextension_py; develop_labextension_py('.', sys_prefix=True, overwrite=True, symlink=False)"
> ```

In another terminal, run JupyterHub:

```bash
pnpm start
```

`jupyterhub_config.py` is written to work unmodified on Windows, macOS, and Linux (all already handled, no action needed — noted here in case any of this ever needs adjusting):

> - JupyterHub launches its proxy (`configurable-http-proxy`, a Node package) via Python's subprocess machinery. On Windows this can't directly execute the `.CMD` wrapper pnpm generates for it (no shell involved to interpret it); on macOS/Linux pnpm generates a plain executable shebang script instead, so there's nothing to fix there, but pointing `c.ConfigurableHTTPProxy.command` straight at the real Node script (`node <script.js>`) works identically either way, so it's done unconditionally rather than branching per OS.
> - The default `LocalProcessSpawner` assumes a POSIX multi-user host: it looks up each user's home directory via the stdlib `pwd` module and drops subprocess privileges via a `preexec_fn` passed to `Popen`. `pwd` doesn't exist on Windows at all, and Windows' process-creation API has no fork/preexec_fn equivalent (`Popen` raises `ValueError` for a non-`None` `preexec_fn` there, regardless of what it does) — so this is a real requirement on Windows, not optional. A small `PortableLocalProcessSpawner` subclass skips both unconditionally on every platform instead: there's no real per-user OS account to drop privileges to in this single-desktop, `DummyAuthenticator`-based setup on any OS anyway, so there's nothing lost by not branching.
> - `Spawner.env_keep` defaults to a near-empty allowlist (deliberately, so secrets like `CONFIGPROXY_AUTH_TOKEN` don't leak into spawned servers) — but that also strips variables the OS itself needs for basic process behavior: `SystemRoot` on Windows (without it, the spawned single-user server crashes on startup with `OSError: [WinError 10106] The requested service provider could not be loaded or initialized`) and `HOME` on macOS/Linux (relied on pervasively — shell/tooling config resolution, `~/.jupyter`, `~/.local`, etc.). `env_keep` only copies a variable if it's actually present in the current process's own environment, so listing every platform's essentials together in one list is safe — each OS just ignores the names that don't apply to it.

Then open <http://127.0.0.1:8888/hub/login> and log in with any username and password.

If JupyterHub is already running, restart it after rebuilding the extension.

## Configuring the username

With `DummyAuthenticator`, there's no separate place to configure a username: whatever you type into the `/hub/login` form's username field _is_ the username — nothing needs to be pre-registered. Logging in with a different username creates/logs into a different Hub user.

To skip the browser entirely — e.g. to script a test directly against a submission endpoint — mint a token for a specific username from the command line instead:

```bash
uv run jupyterhub token <username>
```

This creates that user (if they don't already exist) and prints a raw API token for them, without going through `/hub/login` at all.

## Verify the extension is installed

Run:

```bash
uv run jupyter labextension list
```

You should see an extension named:

```text
markus-jupyter-extension
```

listed as `enabled ok`.

## MarkUs server URL

The extension setting `markusUrl` is the MarkUs server that notebooks are submitted to (default `"https://markus.teach.cs.toronto.edu/markus"`). If MarkUs runs under a relative URL root, include it in the URL, for example `"http://localhost:3000/csc108"`.

To override it for a single user, open **Settings > Settings Editor > Submit to MarkUs** in JupyterLab and set the MarkUs server URL. To override it deployment-wide, set `markusUrl` in an `overrides.json`, as described for `trustedOrigins` [below](#trusted-markus-origins).

Students don't choose the MarkUs server; they only choose the course and assignment when they submit. The submitted filename in MarkUs is always the current notebook's filename.

## Trusted MarkUs origins

Submitting a notebook sends the user's Jupyter API token to the configured [MarkUs server URL](#markus-server-url). The extension setting `trustedOrigins` specifies a list of trusted MarkUs origins (default `["https://markus.teach.cs.toronto.edu"]`)

To override it for a single user, open **Settings > Settings Editor > Submit to MarkUs** in JupyterLab and set the MarkUs origin(s), for example:

```json
{
  "trustedOrigins": ["https://markus.example.com"]
}
```

To override it deployment-wide (recommended for a real deployment, so every user gets it automatically), add an `overrides.json` to JupyterLab's settings directory:

```json
{
  "markus-jupyter-extension:plugin": {
    "trustedOrigins": ["https://markus.example.com"]
  }
}
```

See the [JupyterLab documentation on settings overrides](https://jupyterlab.readthedocs.io/en/stable/user/directories.html#overridesjson) for where `overrides.json` should live.

An origin is the scheme, host, and port only (no path). The `markusUrl` setting must resolve to one of the trusted origins, or the submission is rejected with an error naming the untrusted origin.

**Development only**: when running JupyterHub via `pnpm start`, `http://localhost:3000` is trusted instead, as this is the default MarkUs development origin (see [Local development with MarkUs](#local-development-with-markus)).

## MarkUs backend route

The MarkUs backend should define the Jupyter submission route under the `jupyter` namespace, not the `api` namespace.

In `config/routes.rb`:

```ruby
namespace :jupyter do
  post 'submit', to: 'submissions#submit'
end
```

This maps to:

```text
POST /jupyter/submit
```

and should be handled by:

```text
app/controllers/jupyter/submissions_controller.rb
```

with:

```ruby
module Jupyter
  class SubmissionsController < ApplicationController
    def submit
      # ...
    end
  end
end
```

## MarkUs Jupyter settings

MarkUs should use application settings for JupyterHub/Jupyter Server configuration instead of hardcoded environment variables.

Add a `jupyter_server` namespace to the MarkUs settings file, for example:

```yml
jupyter_server:
  api_origin:
  dev_username:
```

For local development, this may look like:

```yml
jupyter_server:
  api_origin: "http://localhost:8888"
  dev_username: "student_user_name"
```

`api_origin` should point to the JupyterHub/Jupyter Server origin used by MarkUs to fetch user identity and notebook content.

`dev_username` is only for local development when running standalone JupyterLab without a real JupyterHub identity endpoint.

## Local development with MarkUs

The extension's built-in defaults in `schema/plugin.json` point at the production MarkUs server. When you run `pnpm start`, `jupyterhub_config.py` instead points each spawned JupyterLab at `dev/lab-settings/` (via `--LabApp.app_settings_dir`). The `overrides.json` there replaces those defaults with a local MarkUs server:

```json
{
  "markus-jupyter-extension:plugin": {
    "markusUrl": "http://localhost:3000/csc108",
    "trustedOrigins": ["http://localhost:3000"]
  }
}
```

Edit that file if your local MarkUs runs elsewhere, then restart JupyterHub. Values set in **Settings > Settings Editor > Submit to MarkUs** still take precedence over these overrides.

A typical local setup is:

1. Start MarkUs.
2. Start JupyterHub (`pnpm start`) and log in at `http://127.0.0.1:8888/hub/login`.
3. Open a notebook, such as `examples/markus-jupyter-notebook-demo.ipynb`.
4. Click **Submit to MarkUs** in the notebook toolbar.
5. Choose the course, then the assignment.
6. Review the confirmation dialog, which shows the notebook, username, MarkUs URL, course, and assignment the notebook is about to be submitted with/to, and click **Submit** to proceed.

Example:

```bash
# Terminal 1: MarkUs
bin/rails server
```

```bash
# Terminal 2: JupyterHub
pnpm start
```

## Build commands

Build the TypeScript package and labextension (development mode):

```bash
pnpm run build
```

Build for production:

```bash
pnpm run build:prod
```

Build the Python packages (sdist and wheel) into `dist/`. The Python build does not run the JavaScript build, so always run the production build first:

```bash
pnpm run build:prod
uv build
```

Clean generated files:

```bash
pnpm run clean
```

Clean all generated files, including the labextension output:

```bash
pnpm run clean:all
```

## Running tests

To run the test suite:

```bash
pnpm run test
```

To run a subset by name:

```bash
pnpm exec jest -t "normalizeBaseUrl"
```

## Formatting

Code is formatted with [Prettier](https://prettier.io/), pinned to an exact version in `package.json`. The repository's [pre-commit](https://pre-commit.com/) hook runs that same installed version, so run `pnpm install` before committing. To format all files, run:

```bash
pre-commit run --all-files
```

Editors with a Prettier integration (e.g. the VS Code Prettier extension) pick up the version in `node_modules`.

## Uninstall

To remove an installed copy of the extension:

```bash
pip uninstall markus-jupyter-extension
```

To remove a development copy, delete the labextension symlink (or copy) that `jupyter-builder develop` created under the virtual environment's `share` directory:

```bash
rm -rf .venv/share/jupyter/labextensions/markus-jupyter-extension
```

Alternatively, just remove the project's `.venv` and re-sync without it, or start from a fresh virtual environment.

## Troubleshooting

### The Submit to MarkUs button does not appear

Run:

```bash
uv run jupyter labextension list
```

Confirm that `markus-jupyter-extension` appears in the list as `enabled ok`.

If it's missing entirely, JupyterLab likely doesn't know where to find the built extension yet — run the develop step (see [Install the extension for development](#install-the-extension-for-development)):

```bash
uv run jupyter-builder develop . --overwrite
```

If it's listed but stale, rebuild the extension:

```bash
pnpm run build
```

Then restart JupyterHub.

If `markus-jupyter-extension` shows `enabled ok` but the button still doesn't appear, this is likely intentional: the extension checks for a real JupyterHub identity on activation and hides its button entirely when there isn't one (see [Requirements](#requirements)). Check the browser's devtools console for a warning starting with `[Submit to MarkUs] No JupyterHub identity found`. If you see it, you're not actually running under Hub — make sure you started `pnpm start` and are logged in at `http://127.0.0.1:8888/hub/login`, then open the notebook from _that_ session rather than a separately-started one.

### "No MarkUs server URL is configured"

The `markusUrl` setting is empty. Set it in **Settings > Settings Editor > Submit to MarkUs**, or deployment-wide in `overrides.json` (see [MarkUs server URL](#markus-server-url)).

### MarkUs server error

Check that MarkUs has the Jupyter routes:

```text
POST /jupyter/authenticate
GET  /jupyter/courses
GET  /jupyter/assignments
POST /jupyter/submit
```

Also confirm that the `markusUrl` setting is correct, including any relative URL root (e.g. `/csc108`).

### Jupyter token error

The extension uses `PageConfig.getToken()` to provide a Jupyter token to MarkUs. If the Jupyter environment uses cookie or OAuth authentication without a token, token-based fetching may not work without additional backend support.

### "MarkUs origin is not trusted" / "No trusted MarkUs origins are configured"

The `markusUrl` setting doesn't match any origin in the [trusted MarkUs origins](#trusted-markus-origins) setting. This is expected if you're submitting to a MarkUs deployment other than the standard one this extension defaults to (or someone has overridden `trustedOrigins` to an empty list). Add the MarkUs origin (scheme + host + port, no path) to the `trustedOrigins` setting for `markus-jupyter-extension:plugin`, then retry.

### User not found in MarkUs

The JupyterHub username must match a MarkUs `user_name`.

For local development, configure:

```yml
jupyter_server:
  dev_username: "student_user_name"
```

where `student_user_name` is an existing MarkUs user enrolled as a student in the selected course.

### No courses or assignments are available

The course and assignment lists come from MarkUs, for the MarkUs user matching the JupyterHub username:

- **"No active MarkUs course enrollment was found for your account."** The user isn't enrolled in any active MarkUs course.
- **"There are no currently available assignments for this MarkUs course."** The chosen course has no assignments currently open for submission.
- **"A MarkUs assignment is available, but Jupyter/API submission is not enabled for it."** Enable API submissions for the assignment in MarkUs.
