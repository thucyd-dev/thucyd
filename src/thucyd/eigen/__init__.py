"""Consistently oriented eigenvectors.

This subpackage exports the public eigenanalysis functions implemented in
`thucyd.eigen.impl`: `orient_eigenvectors`, which orients an eigenvector
matrix with sign flips and records the embedded rotation angles, and
`generate_oriented_eigenvectors`, which rebuilds the oriented matrix from
those angles. From `thucyd.eigen.types` it exports `OrientedEigensystem`,
the frozen dataclass that `orient_eigenvectors` returns;
`OrientationAngleMatrix` and `EigenvectorAngles`, which hold the angles;
the `OrientationMethod` enum; and the named array types
`EigenvectorMatrix`, `EigenvalueVector` and `RotationMatrix`.
"""

from .impl import generate_oriented_eigenvectors, orient_eigenvectors
from .types import (
    EigenvalueVector,
    EigenvectorAngles,
    EigenvectorMatrix,
    OrientationAngleMatrix,
    OrientationMethod,
    OrientedEigensystem,
    RotationMatrix,
)

# freeze API of the eigen subpackage
__all__ = [
    "orient_eigenvectors",
    "generate_oriented_eigenvectors",
    "OrientedEigensystem",
    "OrientationAngleMatrix",
    "EigenvectorAngles",
    "OrientationMethod",
    "EigenvectorMatrix",
    "EigenvalueVector",
    "RotationMatrix",
]
