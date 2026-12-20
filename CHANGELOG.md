# Changelog

## 0.3.0 (2026-12-20)

Docstrings, type hints and the TestPyPI release job (issue #12). The library behaviour is unchanged.

- numpy-style docstrings on every module and function, with array shapes, every returned value, raised errors and warnings, references and runnable examples. `arcsin` and `arctan2` are documented as equally valid methods for different purposes.
- Precise type hints (`numpy.typing.NDArray`, `Literal`) and a `py.typed` marker, so type checkers and IDEs use them.
- Doctests in the docstrings and the README example run under pytest; ruff checks docstrings (`D`, numpy convention).
- CI job `publish-testpypi` publishes to TestPyPI with trusted publishing.

Packaging, dev environment, lint and CI modernization (issue #10). The library code and its public API are unchanged.

- Requires Python >= 3.12 (was >= 3.7). The next release is 0.3.0 because of this.
- numpy is listed without a version floor; versions are locked in `uv.lock`.
- `pyproject.toml` (PEP 621, hatchling) replaces `setup.py` and `MANIFEST.in`.
- `thucyd.__version__` is read from the installed package metadata.
- Dev environment from uv and `uv.lock`; `scripts/make-venv` builds the shared venv.
- ruff replaces black and flake8.
- CI runs on the official uv images: lint, pytest on 3.12/3.13/3.14, build, secret detection. conda is no longer used in CI.
- A `Dockerfile` reproduces the CI environment.
- The conda-forge reference recipe uses hatchling and `python_min`.

Tests converted from unittest to native pytest (issue #11). The library code is unchanged.

- Tests are module-level functions with plain asserts; `subTest` loops are `@pytest.mark.parametrize` cases.
- A vacuous sort assertion now checks the order, and a test-name typo is fixed.
- ruff checks pytest style (`PT`).


## 0.2.7 (2024-04-27)

README updates.


## 0.2.6 (2024-04-27)

Docstring fixes for correctness and to address problematic hover rendering.


## 0.2.5 (2024-01-27)

Revised the implementation of the arctan2 angle solver to account for sparsity. There is now a fast path for density vectors and a slow path for sparse vectors.

Revised floating point comparisons to compare abs value with eps. 

Harmonized the full-dimension size for all unit tests.


## 0.2.4 (2024-01-02)

Docstring and url fixes.


## 0.2.3 (2023-12-28)

Adds a second method to orient an eigenbasis. The new method uses the modified `arctan2` method and is currently undocumented. The defaults on the `orient_eigenvectors` function lead to a call of the version 0.2.1 implementation, so no change will be noticed.

There is now a `FutureWarning` on the shape of input eigenvalues `E`: while this version continues to allow square-matrix `E`, in the future `E` must be a vector. 


## 0.1.2 (2019-07-08)

First release. See [A consistently oriented basis for eigenanalysis](https://link.springer.com/article/10.1007/s41060-020-00227-z) for theory and implementation.
