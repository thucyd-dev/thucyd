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
>>> V = np.eye(3).dot(np.diag([1., -1., 1.]))
>>> E = np.arange(3)[::-1]
>>> result = thucyd.eigen.orient_eigenvectors(V, E)
>>> result.V
array([[1., 0., 0.],
       [0., 1., 0.],
       [0., 0., 1.]])
>>> result.sign_flips
array([ 1., -1.,  1.])
>>> result.method
'arcsin'

```

`orient_eigenvectors` returns an `OrientedEigensystem`, a frozen dataclass whose fields are read by name: `V`, `E`, `sign_flips`, `angles_matrix`, `sort_indices` and `method`. `thucyd.eigen.generate_oriented_eigenvectors(result.angles_matrix)` rebuilds `result.V` from the angles.


## Orientation Methods

`orient_eigenvectors` offers two methods, selected with `method=`. They are equally valid and serve different purposes: `arcsin`, the default, is principally for temporally sequential regressions, and its angles span [-π/2, π/2]; `arctan2` is for temporally sequential covariance analysis, and its angles span [-π, π].


## Upgrading from 0.x

In 1.0.0, `orient_eigenvectors` returns an `OrientedEigensystem` instead of a 5-tuple, and the result can no longer be unpacked by position. Read the fields by name:

| 0.x tuple position | 1.0 field |
|---|---|
| 0 `Vor` | `V` |
| 1 `Eor` | `E` |
| 2 `sign_flip_vector` | `sign_flips` |
| 3 `theta_matrix` | `angles_matrix` |
| 4 `sort_indices` | `sort_indices` |

The new `method` field records which method produced the result. For example, `Vor, Eor, signs, thetas, _ = orient_eigenvectors(V, E)` becomes `result = orient_eigenvectors(V, E)`, then `result.V`, `result.E`, `result.sign_flips` and `result.angles_matrix`.


## Package Dependency

The only dependencies `thucyd` has at this time are [python >= 3.12](https://www.python.org/) and [numpy](https://www.numpy.org/). 


## About `thucyd`

[Thucydides](https://en.wikipedia.org/wiki/Thucydides) was the first Western writer and historian who applied scientific principles to the recording of Western history. Although Herodotus, who predates Thucydides by less than a generation, started the transformation away from the epic poetry enshrined by Homer to a more objective record, it was Thucydides who engaged in inquiry and cross validation of all accounts in his History of the Peloponnesian Wars.


## Buell Lane Press

[Buell Lane Press](https://buell-lane-press.co) is the package sponsor. 


