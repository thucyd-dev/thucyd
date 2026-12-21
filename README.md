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

`thucyd` (thoo'-sid) delivers a reference implementation of advanced eigenanalysis tools. When more performant libraries are created (elsewhere) then they can use this version as a golden source. 

See [A consistently oriented basis for eigenanalysis](https://link.springer.com/article/10.1007/s41060-020-00227-z) (2020) in the _International Journal of Data Science and Analytics_ and [A consistently oriented basis for eigenanalysis: improved directional statistics](https://link.springer.com/article/10.1007/s41060-024-00570-5) (2024), also in the _International Journal of Data Science and Analytics_ (preprint [arXiv:2402.08139](https://arxiv.org/abs/2402.08139)), for details of the functions provided in `thucyd`.


## Package Installation

The two package hosts for `thucyd` are [PyPi](https://pypi.org/project/thucyd/) and [Conda-Forge](). The packages are identical and the only difference is the means of delivery. From PyPi, use `pip`,

```bash
$ pip install thucyd
```

and from Conda-Forge use `conda`:

```bash
$ conda install -c conda-forge thucyd
```

Once installed, the package is importable to Python:

```python
>>> import thucyd

```

A quick example call to the `eigen` subpackage would be

```python
>>> import numpy as np
>>> from thucyd.eigen import OrientationMethod
>>> V = np.eye(3).dot(np.diag([1., -1., 1.]))
>>> E = np.arange(3)[::-1]
>>> result = thucyd.eigen.orient_eigenvectors(V, E)
>>> result.method is OrientationMethod.ARCTAN2
True
>>> result.Vor
array([[ 1.,  0.,  0.],
       [ 0., -1.,  0.],
       [ 0.,  0., -1.]])
>>> result.sign_flip_vector
array([ 1,  1, -1])
>>> angles = result.orientation_angles.eigenvector_angles(0)
>>> angles.azimuth, angles.inclinations
(0.0, array([0.]))
>>> arcsin = thucyd.eigen.orient_eigenvectors(V, E, method=OrientationMethod.ARCSIN)
>>> arcsin.sign_flip_vector
array([ 1., -1.,  1.])

```

`orient_eigenvectors` returns an `OrientedEigensystem`, a frozen dataclass whose fields are read by name: `Vor`, `Eor`, `sign_flip_vector`, `orientation_angles`, `sort_indices`, `method` and `orient_to_first_orthant`. `thucyd.eigen.generate_oriented_eigenvectors(result.orientation_angles)` rebuilds `result.Vor` from the angles.


## Orientation Methods

`orient_eigenvectors` offers two methods, selected with `method=` as a `thucyd.eigen.OrientationMethod` or its string value. They are equally valid and serve different purposes:

- `OrientationMethod.ARCSIN` (`"arcsin"`) is principally for temporally sequential regressions. All of its angles span [-π/2, π/2].
- `OrientationMethod.ARCTAN2` (`"arctan2"`) is for temporally sequential covariance analysis. Its azimuths span [-π, π] and its inclinations [-π/2, π/2].

`ARCTAN2` is the default. The angles come back as an `OrientationAngleMatrix`: row `k` holds eigenvector `k`'s Givens angles, with the azimuth (major angle) at `[k, k+1]` and the inclinations (minor angles) after it. `result.orientation_angles.eigenvector_angles(k)` returns them by name, `print(result.orientation_angles)` shows the matrix, and `np.asarray` or `to_numpy()` gives a plain array.


## Upgrading from 1.0.0

1.0.0 is yanked: 1.1.0 corrects its API, and it is the first 1.x release to build on. The algorithms are unchanged.

| 1.0.0 | 1.1.0 |
|---|---|
| `result.V` | `result.Vor` |
| `result.E` | `result.Eor` |
| `result.sign_flips` | `result.sign_flip_vector` |
| `result.angles_matrix` | `result.orientation_angles`, an `OrientationAngleMatrix` |
| `result.method`, a string | `result.method`, an `OrientationMethod` (it still equals its string) |
| | `result.orient_to_first_orthant`, the flag as passed |
| `generate_oriented_eigenvectors(angles_matrix=...)` | `generate_oriented_eigenvectors(orientation_angles=...)` |

`generate_oriented_eigenvectors(result.orientation_angles)` accepts the `OrientationAngleMatrix` or a plain array. An unknown `method` now raises `ValueError` (it was `RuntimeError`), and malformed `V` or `E` raise `ValueError` saying what is wrong.

### The default method is now `arctan2`

`orient_eigenvectors(V, E)` uses `OrientationMethod.ARCTAN2`; in 1.0.0 it used `arcsin`. To keep the 1.0.0 results, pass `method=OrientationMethod.ARCSIN` (or `method="arcsin"`).

### `E` must be a vector

`E` must be a 1-D vector of eigenvalues with one entry per column of `V`. A diagonal eigenvalue matrix, accepted with a deprecation warning up to 1.0.0, now raises `ValueError`; pass `np.diag(E)` instead.


## Upgrading from 0.x

Since 1.0, `orient_eigenvectors` returns an `OrientedEigensystem` instead of a 5-tuple, and the result can no longer be unpacked by position. Read the fields by name:

| 0.x tuple position | 1.1 field |
|---|---|
| 0 `Vor` | `Vor` |
| 1 `Eor` | `Eor` |
| 2 `sign_flip_vector` | `sign_flip_vector` |
| 3 `theta_matrix` | `orientation_angles` |
| 4 `sort_indices` | `sort_indices` |

The `method` and `orient_to_first_orthant` fields record how the result was produced. For example, `Vor, Eor, signs, thetas, _ = orient_eigenvectors(V, E, method="arcsin")` becomes `result = orient_eigenvectors(V, E, method="arcsin")`, then `result.Vor`, `result.Eor`, `result.sign_flip_vector` and `result.orientation_angles`. Note that the default method in 0.x was `arcsin`, and in 1.1 it is `arctan2`.


## Package Dependency

The only dependencies `thucyd` has at this time are [python >= 3.12](https://www.python.org/) and [numpy](https://www.numpy.org/). 


## About `thucyd`

[Thucydides](https://en.wikipedia.org/wiki/Thucydides) was the first Western writer and historian who applied scientific principles to the recording of Western history. Although Herodotus, who predates Thucydides by less than a generation, started the transformation away from the epic poetry enshrined by Homer to a more objective record, it was Thucydides who engaged in inquiry and cross validation of all accounts in his History of the Peloponnesian Wars.


## Buell Lane Press

[Buell Lane Press](https://buell-lane-press.co) is the package sponsor. 


