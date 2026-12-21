"""Consistently oriented eigenvectors.

This subpackage exports the public eigenanalysis functions implemented in
`thucyd.eigen.impl`: `orient_eigenvectors`, which orients an eigenvector
matrix with sign flips and records the embedded rotation angles, and
`generate_oriented_eigenvectors`, which rebuilds the oriented matrix from
those angles. It also exports `OrientedEigensystem`, the frozen dataclass
that `orient_eigenvectors` returns, from `thucyd.eigen.types`.
"""

# load .impl select functions into eigen namespace
from .impl import *  # noqa F403
from .types import OrientedEigensystem

# freeze API of the eigen subpackage
__all__ = [*impl.__all__, "OrientedEigensystem"]  # noqa F405
