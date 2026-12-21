"""Reference library for advanced eigenanalysis.

`thucyd` is a reference implementation of the consistently oriented
eigenbasis described in Damask (2020) and Damask (2024). Faster
implementations elsewhere can use it as a golden source.

The public entry points live in the `thucyd.eigen` subpackage:

- `thucyd.eigen.orient_eigenvectors` orients an eigenvector matrix to within
  a rotation of the identity and returns the embedded rotation angles in a
  `thucyd.eigen.OrientedEigensystem`.
- `thucyd.eigen.OrientedEigensystem` is the frozen dataclass that holds that
  result, read by field name.
- `thucyd.eigen.generate_oriented_eigenvectors` rebuilds the oriented
  eigenvector matrix, or one of its constituent rotations, from those angles.
"""

from importlib.metadata import version

# single version source: [project].version in pyproject.toml
__version__ = version("thucyd")

# load eigen subpackage into thucyd package namespace
from . import eigen

# declare public API subpackages
__all__ = ["eigen"]
