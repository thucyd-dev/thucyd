# Changelog

## 1.1.1 (2026-12-21)

### Documentation

- The README describes the current API: its inputs, the result, the orientation methods and the orientation angles.
- The 2024 paper is cited by its journal DOI only.


## 1.1.0 (2026-12-21)

Corrects the 1.0.0 API. The algorithms are unchanged.

### Changed

- The fields of the `orient_eigenvectors` result are `Vor`, `Eor`, `sign_flip_vector`, `orientation_angles`, `sort_indices`, `method` and `orient_to_first_orthant`.
- The default method is `arctan2`. Pass `method="arcsin"` for the previous default.
- `method` accepts an `OrientationMethod` or its string value. An unknown method raises `ValueError`.
- `E` must be a vector of eigenvalues.
- The parameter of `generate_oriented_eigenvectors` is `orientation_angles`.

### Added

- `OrientationMethod`: `ARCSIN`, principally for temporally sequential regressions, and `ARCTAN2`, for temporally sequential covariance analysis.
- `OrientationAngleMatrix`, the Givens angles. `eigenvector_angles(k)` returns eigenvector `k`'s azimuth and inclinations, and `to_numpy()` returns a plain array.
- The result records `orient_to_first_orthant`.
- A clear `ValueError` when `V` or `E` is malformed.
- Named array types for IDE hints: `EigenvectorMatrix`, `EigenvalueVector`, `RotationMatrix`.

### Removed

- Passing `E` as a diagonal matrix, and its `FutureWarning`.

### Upgrading from 0.2.7

```python
# 0.2.7
Vor, Eor, signs, thetas, _ = thucyd.eigen.orient_eigenvectors(V, E)

# 1.1.0
result = thucyd.eigen.orient_eigenvectors(V, E, method="arcsin")
Vor, Eor, signs = result.Vor, result.Eor, result.sign_flip_vector
thetas = result.orientation_angles.to_numpy()  # same array as before
```


## 1.0.0 (2026-12-21) — yanked

Superseded by 1.1.0. It introduced `OrientedEigensystem`, the dataclass returned by `orient_eigenvectors` in place of a tuple.


## 0.3.0 (2026-12-20)

Published to TestPyPI only.

- Requires Python ≥ 3.12.
- Complete docstrings and type hints, with a `py.typed` marker for type checkers and IDEs.
- Packaging is defined in `pyproject.toml`; `setup.py` is gone.


## 0.2.7 (2024-04-27)

- README updates.


## 0.2.6 (2024-04-27)

- Docstring fixes, for correctness and for rendering in IDE hover help.


## 0.2.5 (2024-01-27)

- The `arctan2` angle solver accounts for sparse eigenvectors: a fast path handles dense vectors, and a slow path sparse ones.
- Floating-point comparisons compare absolute values against machine epsilon.


## 0.2.4 (2024-01-02)

- Docstring and URL fixes.


## 0.2.3 (2023-12-28)

- A second orientation method, using a modified `arctan2`. The default remains the earlier method.
- A `FutureWarning` when `E` is passed as a square matrix instead of a vector.


## 0.1.2 (2019-07-08)

- First release. See [A consistently oriented basis for eigenanalysis](https://link.springer.com/article/10.1007/s41060-020-00227-z) for the theory and implementation.
