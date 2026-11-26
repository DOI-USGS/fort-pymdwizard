# Python Environment

This project uses the Python environment at `../pymdwizard/python.exe` (relative to the workspace root). Use that interpreter for all Python commands.

## Shell environment

- Before running Python, pytest, or anything that imports GDAL/fiona in a
  terminal, run `conda deactivate` so no conda environment (including base)
  is active. With (base) active, fiona loaded GDAL 3.12.2 instead of this
  project's GDAL 3.10.3, and `from osgeo import gdal_array` failed with
  Windows error 0xc0000139.
- Always call the interpreter by path (`../pymdwizard/python.exe`), never
  plain `python`.
