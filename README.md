<img src="https://gitlab.com/thucyd-dev/thucyd/raw/master/images/thucyd-tile-logo.1500px.png" alt="thucyd-logo" height="150">

# Advanced Eigenanalysis

[![pipeline status](https://gitlab.com/thucyd-dev/thucyd/badges/master/pipeline.svg)](https://gitlab.com/thucyd-dev/thucyd/pipelines)
[![coverage report](https://gitlab.com/thucyd-dev/thucyd/badges/master/coverage.svg)](https://gitlab.com/thucyd-dev/thucyd/commits/master)
[![license](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://gitlab.com/thucyd-dev/thucyd/blob/master/LICENSE)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![python versions](https://img.shields.io/badge/py-%3E%3D3.12-blue)](https://pypi.python.org/pypi/thucyd)
[![numpy](https://img.shields.io/badge/numpy-blue)](https://www.numpy.org/)
[![pypi version](https://img.shields.io/pypi/v/thucyd.svg)](https://pypi.python.org/pypi/thucyd)
[![Conda Version](https://img.shields.io/conda/vn/conda-forge/thucyd.svg)](https://anaconda.org/conda-forge/thucyd)

## What is `thucyd`?

`thucyd` (thoo'-sid) is a reference implementation of advanced eigenanalysis tools. More performant implementations elsewhere can use it as a golden source.

The theory is in [A consistently oriented basis for eigenanalysis](https://link.springer.com/article/10.1007/s41060-020-00227-z) (2020) and [A consistently oriented basis for eigenanalysis: improved directional statistics](https://link.springer.com/article/10.1007/s41060-024-00570-5) (2024), both in the _International Journal of Data Science and Analytics_.


## Installation

`thucyd` is published on [PyPI](https://pypi.org/project/thucyd/) and [conda-forge](https://anaconda.org/conda-forge/thucyd), and the two packages are identical. With `pip`:

```bash
$ pip install thucyd
```

With `conda`:

```bash
$ conda install -c conda-forge thucyd
```


## Quick start

Orient the eigenvectors of a covariance matrix so that the first eigenvector points into the first orthant:

```python
>>> # imports, and compact printing of arrays
>>> import numpy as np
>>> import thucyd
>>> np.set_printoptions(precision=4, suppress=True)
>>> # a 3x3 covariance matrix
>>> C = np.array([[4.0, 2.0, 0.6], [2.0, 3.0, 0.5], [0.6, 0.5, 1.0]])
>>> C
array([[4. , 2. , 0.6],
       [2. , 3. , 0.5],
       [0.6, 0.5, 1. ]])
>>> # eigendecomposition: eigenvalues ascend, eigenvector signs are arbitrary
>>> E, V = np.linalg.eigh(C)
>>> E
array([0.8691, 1.4395, 5.6914])
>>> V
array([[-0.1028, -0.6212, -0.7769],
       [-0.1348,  0.7825, -0.6078],
       [ 0.9855,  0.0423, -0.1641]])
>>> # orient the eigenvectors, with the first one in the first orthant
>>> result = thucyd.eigen.orient_eigenvectors(V, E, orient_to_first_orthant=True)
>>> # the method used (the default)
>>> result.method
<OrientationMethod.ARCTAN2: 'arctan2'>
>>> # eigenvalues, now in descending order
>>> result.Eor
array([5.6914, 1.4395, 0.8691])
>>> # oriented eigenvectors, as columns in the same order
>>> result.Vor
array([[ 0.7769, -0.6212, -0.1028],
       [ 0.6078,  0.7825, -0.1348],
       [ 0.1641,  0.0423,  0.9855]])
>>> # the sign flip applied to each sorted column of V
>>> result.sign_flip_vector
array([-1,  1,  1])
>>> # Givens angles: row k holds eigenvector k's angles
>>> print(result.orientation_angles)
[[0.     0.6639 0.1649]
 [0.     0.     0.0429]
 [0.     0.     0.    ]]
>>> # azimuth and inclinations of the first eigenvector (zero-based index)
>>> angles = result.orientation_angles.eigenvector_angles(0)
>>> round(angles.azimuth, 4), angles.inclinations
(0.6639, array([0.1649]))
>>> # rebuild the oriented eigenvectors from the angles
>>> R = thucyd.eigen.generate_oriented_eigenvectors(result.orientation_angles)
>>> np.allclose(R, result.Vor)
True

```


## Inputs

`orient_eigenvectors(V, E, method=OrientationMethod.ARCTAN2, orient_to_first_orthant=False)` takes:

| Argument | Contents |
|---|---|
| `V` | Eigenvector matrix, shape `(n, n)`, one eigenvector per column. |
| `E` | Eigenvalue vector, shape `(n,)`, one eigenvalue per column of `V`. |
| `method` | An `OrientationMethod`, or its string value (see below). The default is `ARCTAN2`. |
| `orient_to_first_orthant` | Whether the first eigenvector should point into the first orthant. Used by `ARCTAN2` only. |

If `V` is not a square matrix, or `E` is not a vector of matching length, a `ValueError` is raised that says what is wrong. To pass a diagonal eigenvalue matrix, pass `np.diag(E)`.


## Result

`orient_eigenvectors` returns an `OrientedEigensystem`, a frozen dataclass whose fields are read by name:

| Field | Contents |
|---|---|
| `Vor` | Oriented eigenvector matrix, shape `(n, n)`. |
| `Eor` | Eigenvalues aligned with the columns of `Vor`, shape `(n,)`. |
| `sign_flip_vector` | The ±1 sign applied to each column of the sorted `V`. |
| `orientation_angles` | The Givens angles, as an `OrientationAngleMatrix` (see below). |
| `sort_indices` | The permutation that sorts `V`: `Vsort = V[:, sort_indices]`. |
| `method` | The `OrientationMethod` used. |
| `orient_to_first_orthant` | The flag, as passed. |

`thucyd.eigen.generate_oriented_eigenvectors(result.orientation_angles)` rebuilds `result.Vor` from the angles.


## Orientation methods

There are two methods, selected with `method=`. They are equally valid and serve different purposes:

| Method | Purpose | Angle ranges |
|---|---|---|
| `OrientationMethod.ARCTAN2` (`"arctan2"`), the default | Temporally sequential covariance analysis | Azimuths [-π, π]; inclinations [-π/2, π/2] |
| `OrientationMethod.ARCSIN` (`"arcsin"`) | Temporally sequential regressions | All angles [-π/2, π/2] |


## Orientation angles

`result.orientation_angles` is an `OrientationAngleMatrix`, a strictly upper-triangular `(n, n)` matrix of Givens angles. Row `k` holds the angles of eigenvector `k`, counting from zero:

1. **The azimuth**, the major angle, is at `[k, k+1]`.
2. **The inclinations**, the minor angles, follow it in the same row.

It provides:

| Use | Gives |
|---|---|
| `eigenvector_angles(k)` | The azimuth and inclinations of eigenvector `k`, by name. |
| `print(...)` | The matrix, printed as a NumPy array. |
| `to_numpy()` or `np.asarray(...)` | A plain NumPy array. |


## Dependencies

[Python >= 3.12](https://www.python.org/) and [NumPy](https://www.numpy.org/).


## About `thucyd`

[Thucydides](https://en.wikipedia.org/wiki/Thucydides) was the first Western writer and historian who applied scientific principles to the recording of Western history. Although Herodotus, who predates Thucydides by less than a generation, started the transformation away from the epic poetry enshrined by Homer to a more objective record, it was Thucydides who engaged in inquiry and cross validation of all accounts in his History of the Peloponnesian Wars.


## Buell Lane Press

[Buell Lane Press](https://buell-lane-press.co) is the package sponsor.
