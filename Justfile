# Build all maps in an event folder (e.g. `just build general`)
build folder:
    for f in {{folder}}/*.py; do uv run "$f"; done

# Build every event folder's maps
build-all:
    just build general
    just build d11_bookclub_6_24_26

# Serve the project root so generated HTML maps can be viewed/screenshotted
serve port="8000":
    uv run python -m http.server {{port}}

# Build the GitHub Pages index + thumbnails (run after `just build-all`)
build-index:
    uv run build_index.py
