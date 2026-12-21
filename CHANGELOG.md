# Changelog

## 1.1.0 (2026-12-21)

**1.0.0 is yanked.** 1.1.0 corrects the 1.0.0 public API: the result uses the author's names and types, the method is an enum defaulting to `arctan2`, and the angles are a class (issue #15). The algorithms and the internal functions are unchanged.

### Changed (breaking relative to 1.0.0)

- `OrientedEigensystem` fields are renamed:

  | 1.0.0 | 1.1.0 |
  |---|---|
  | `V` | `Vor` |
  | `E` | `Eor` |
  | `sign_flips` | `sign_flip_vector` |
  | `angles_matrix` | `orientation_angles` (an `OrientationAngleMatrix`) |

  `method` is now an `OrientationMethod`, which still equals its string.
- The default method of `orient_eigenvectors` is `arctan2` (was `arcsin`). Pass `method="arcsin"` to keep the 1.0.0 results.
- `E` must be a vector; a diagonal eigenvalue matrix raises `ValueError`.
- An unknown `method` raises `ValueError` listing the valid methods (was `RuntimeError`).
- `generate_oriented_eigenvectors` takes `orientation_angles` (was `angles_matrix`), as an `OrientationAngleMatrix` or a plain array, and returns a `RotationMatrix`.

Before (1.0.0):

```python
result = thucyd.eigen.orient_eigenvectors(V, E)
Vor, signs = result.V, result.sign_flips
R = thucyd.eigen.generate_oriented_eigenvectors(result.angles_matrix)
```

After (1.1.0):

```python
result = thucyd.eigen.orient_eigenvectors(V, E, method="arcsin")
Vor, signs = result.Vor, result.sign_flip_vector
R = thucyd.eigen.generate_oriented_eigenvectors(result.orientation_angles)
```

### Added

- `OrientationMethod`, a `StrEnum` with `ARCSIN` (principally for temporally sequential regressions) and `ARCTAN2` (for temporally sequential covariance analysis).
- `OrientationAngleMatrix`, a read-only, strictly upper-triangular matrix of Givens angles, with `eigenvector_angles(k)`, `to_numpy()`, `n`, NumPy interoperability (`np.asarray`, `np.degrees`) and a printable form.
- `EigenvectorAngles`, the azimuth and inclinations of one eigenvector, returned by `eigenvector_angles`.
- The type aliases `EigenvectorMatrix`, `EigenvalueVector` and `RotationMatrix`, used in the public signatures.
- `OrientedEigensystem.orient_to_first_orthant` records the flag as passed.
- `orient_eigenvectors` validates its inputs: `V` must be 2-D and square, and `E` a vector of the same length, or a `ValueError` says what is wrong.
- Test coverage is enforced at 100% of lines and branches (`fail_under = 100`).

### Removed

- Matrix `E` and its `FutureWarning`.
- `thucyd.eigen.impl.handle_eigenvalue_input`.


## 1.0.0 (2026-12-21)

The public result of `orient_eigenvectors` is a named, frozen dataclass instead of a 5-tuple, so fields can be added or reordered later without breaking callers (issue #13). The algorithms and the internal functions are unchanged.

### Breaking

`orient_eigenvectors` returns an `OrientedEigensystem` instead of a tuple. The result can no longer be unpacked by position; read its fields by name:

| 0.x tuple position | 1.0 field |
|---|---|
| 0 `Vor` | `V` |
| 1 `Eor` | `E` |
| 2 `sign_flip_vector` | `sign_flips` |
| 3 `theta_matrix` | `angles_matrix` |
| 4 `sort_indices` | `sort_indices` |

Before (0.x):

```python
Vor, Eor, signs, thetas, _ = thucyd.eigen.orient_eigenvectors(V, E)
R = thucyd.eigen.generate_oriented_eigenvectors(thetas)
```

After (1.0):

```python
result = thucyd.eigen.orient_eigenvectors(V, E)
Vor, signs = result.V, result.sign_flips
R = thucyd.eigen.generate_oriented_eigenvectors(result.angles_matrix)
```

`OrientedEigensystem` is frozen (fields cannot be reassigned), keyword-only, slotted, and compares by identity.

### Added

- The `method` field records which method (`"arcsin"` or `"arctan2"`) produced the result.
- `OrientedEigensystem` is exported from `thucyd.eigen`.
- CI job `publish-pypi` publishes to PyPI with trusted publishing, and a `release` job creates the `thucyd-<version>` tag and its GitLab Release.

### Changed

- The two methods are described as equally valid, for different purposes: `arcsin` is principally for temporally sequential regressions, and `arctan2` is for temporally sequential covariance analysis.
- Development status is Production/Stable (was Beta).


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
