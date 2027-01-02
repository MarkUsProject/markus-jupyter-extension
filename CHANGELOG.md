# Changelog

## [unreleased]

This release replaces the classic Jupyter Notebook extension with a new JupyterLab extension, published under the same package name.

- Replaced the classic Notebook (`notebook` 6.x) extension with a JupyterLab 4 extension. Classic Notebook is no longer supported.
- Submissions now require JupyterHub, and a MarkUs instance that provides the `/jupyter` routes. MarkUs fetches the notebook from JupyterHub/Jupyter Server using the user's Jupyter token, so `markus-api-key.txt` files are no longer used.
- Students now choose the course and assignment when they submit. The `"markus"` notebook metadata is no longer used.
- Added the `markusUrl` and `trustedOrigins` settings, under the plugin ID `markus-jupyter-extension:plugin`
- Removed the `notebook` dependency and the `jupyterlab` extra
- Removed the upper bound on the Python version (now 3.10+)
- Consolidated project configuration into `pyproject.toml` and to use uv
- Switched the build backend from hatchling to uv-build. Building the package now requires running `pnpm run build:prod` first.
- Renamed source directory to `markus_jupyter_extension` (replaced hyphens with underscores)
- Added GitHub Actions workflows to run the test suite and to publish to PyPI on release
