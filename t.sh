#!/bin/sh
# Run the Python tests: ./t.sh [pytest arguments]
exec uv run -q --python 3.13 --with pandas --with "scipy>=1.16" --with openpyxl --with pytest python -m pytest -q "$@"
