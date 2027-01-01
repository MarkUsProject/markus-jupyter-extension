def _jupyter_labextension_paths():
    # Used by `jupyter-builder develop` in a source checkout. `src` is relative to this package.
    return [
        {
            "src": "../data/share/jupyter/labextensions/markus-jupyter-extension",
            "dest": "markus-jupyter-extension",
        }
    ]
