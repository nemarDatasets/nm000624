# Conversion code

## Shipped helpers and provenance

Conversion scripts: `code/convert_rossion.py`.

The helper is included for reproducible conversion support. It has no dependency on repository-specific absolute paths.

| file | role |
|---|---|
| `code/bv.py` | BrainVision/TSV/JSON writing and signal checks |

The released dataset files, not a re-run, are the reference. The root README and metadata were edited after conversion.

Third-party Python packages imported (not shipped): `h5py`, `numpy`, `scipy`. Every other import resolves to the Python standard library or to a file in this `code/` folder.

`PATHS.md` lists the portable placeholders used by the conversion script.
