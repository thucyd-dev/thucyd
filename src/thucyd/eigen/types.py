"""Result and argument types of the public eigenanalysis API.

Public results are frozen, keyword-only dataclasses, so that fields can be
added or reordered in later releases without breaking callers. The module
also defines the named array types used in the public signatures, the
`OrientationMethod` enum, and `OrientationAngleMatrix`, which holds the
Givens angles of an oriented eigenvector matrix.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, TypeAlias

import numpy as np
from numpy.typing import DTypeLike, NDArray

# define API exposure
__all__ = [
    "EigenvectorMatrix",
    "EigenvalueVector",
    "RotationMatrix",
    "OrientationMethod",
    "EigenvectorAngles",
    "OrientationAngleMatrix",
    "OrientedEigensystem",
]


# -----------------------------------------------------------------------------
# Named array types
# -----------------------------------------------------------------------------

EigenvectorMatrix: TypeAlias = NDArray[np.floating]
"""Eigenvector matrix of shape (n, n) whose columns are the eigenvectors."""

EigenvalueVector: TypeAlias = NDArray[Any]
"""Eigenvalue vector of shape (n,)."""

RotationMatrix: TypeAlias = NDArray[np.floating]
"""Rotation matrix `R` of shape (n, n)."""


# -----------------------------------------------------------------------------
# Orientation method
# -----------------------------------------------------------------------------


class OrientationMethod(StrEnum):
    """Orientation method of `orient_eigenvectors`.

    The two methods are equally valid and serve different purposes.
    ``ARCTAN2`` is the default. A member equals its string value, so
    ``method="arcsin"`` and ``method=OrientationMethod.ARCSIN`` are the same.

    Attributes
    ----------
    ARCSIN : str
        ``"arcsin"``: principally for temporally sequential regressions. All
        angles span [-pi/2, pi/2].
    ARCTAN2 : str
        ``"arctan2"``: for temporally sequential covariance analysis. Uses the
        modified arctan2 method; the azimuth spans [-pi, pi] and the
        inclinations span [-pi/2, pi/2].

    Examples
    --------
    >>> from thucyd.eigen import OrientationMethod
    >>> OrientationMethod("arcsin") is OrientationMethod.ARCSIN
    True
    >>> OrientationMethod.ARCTAN2 == "arctan2"
    True
    """

    ARCSIN = "arcsin"  # principally for temporally sequential regressions
    ARCTAN2 = "arctan2"  # for temporally sequential covariance analysis


# -----------------------------------------------------------------------------
# Orientation angles
# -----------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class EigenvectorAngles:
    """Givens angles of one eigenvector, from `OrientationAngleMatrix`.

    Attributes
    ----------
    azimuth : float
        The major angle, ``M[k, k+1]``.
    inclinations : numpy.ndarray, shape (n - k - 2,)
        The minor angles, ``M[k, k+2:]``. Empty for ``k = n - 2``.

    See Also
    --------
    OrientationAngleMatrix.eigenvector_angles : Produce an
        `EigenvectorAngles`.
    """

    azimuth: float
    inclinations: NDArray[np.floating]


@dataclass(frozen=True, slots=True, eq=False)
class OrientationAngleMatrix:
    """Givens angles embedded in an oriented eigenvector matrix.

    The matrix is square and strictly upper triangular. Row `k` holds the
    Givens angles of the rotation `R_k` for eigenvector `k` (base 0): the
    azimuth (major angle) at ``[k, k+1]``, then the inclinations (minor
    angles) at ``[k, k+2:]``. The last row holds no angles.

    For `OrientationMethod.ARCTAN2` the azimuth spans [-pi, pi] and the
    inclinations span [-pi/2, pi/2]. For `OrientationMethod.ARCSIN` all
    angles span [-pi/2, pi/2].

    The stored array is a read-only float copy of the input, so the
    invariant cannot be broken in place. `to_numpy` returns a writable copy,
    and NumPy functions such as ``np.asarray`` and ``np.degrees`` accept the
    instance directly.

    Parameters
    ----------
    values : numpy.ndarray, shape (n, n)
        Strictly upper-triangular matrix of Givens angles.

    Attributes
    ----------
    values : numpy.ndarray, shape (n, n)
        Read-only copy of the angles.

    Raises
    ------
    ValueError
        If `values` is not 2-D and square, or is not zero on and below the
        diagonal.

    See Also
    --------
    thucyd.eigen.generate_oriented_eigenvectors : Rebuild the rotation from
        the angles.

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen import OrientationAngleMatrix
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> m = OrientationAngleMatrix(
    ...     np.array([[0.0, 0.5, 0.25], [0.0, 0.0, -0.1], [0.0, 0.0, 0.0]])
    ... )
    >>> m.n
    3
    >>> angles = m.eigenvector_angles(0)
    >>> angles.azimuth
    0.5
    >>> angles.inclinations
    array([0.25])
    >>> m.eigenvector_angles(1).inclinations
    array([], dtype=float64)
    >>> print(m)
    [[ 0.    0.5   0.25]
     [ 0.    0.   -0.1 ]
     [ 0.    0.    0.  ]]
    >>> a = m.to_numpy()
    >>> a[0, 1] = 1.0
    >>> float(m.values[0, 1])
    0.5
    """

    values: NDArray[np.floating]

    def __post_init__(self) -> None:
        """Check the layout and store a read-only copy of `values`.

        Raises
        ------
        ValueError
            If `values` is not 2-D and square, or is not zero on and below
            the diagonal.
        """
        values = np.array(self.values, dtype=float)
        if values.ndim != 2 or values.shape[0] != values.shape[1]:
            raise ValueError(
                "OrientationAngleMatrix values must be a 2-D square array, "
                f"got shape {values.shape}"
            )
        if not np.all(np.tril(values) == 0):
            raise ValueError(
                "OrientationAngleMatrix values must be strictly upper "
                "triangular (zero on and below the diagonal)"
            )
        values.flags.writeable = False
        object.__setattr__(self, "values", values)

    @property
    def n(self) -> int:
        """Return the dimension `n` of the space."""
        return int(self.values.shape[0])

    def eigenvector_angles(self, k: int) -> EigenvectorAngles:
        """Return the Givens angles of eigenvector `k`.

        The azimuth is read by position, at ``[k, k+1]``, so an angle that
        is exactly 0, as for a sparse eigenvector, is reported as such.

        Parameters
        ----------
        k : int
            Base(0) index of the eigenvector, ``0 <= k <= n - 2``. Negative
            indices are not accepted.

        Returns
        -------
        EigenvectorAngles
            The azimuth ``values[k, k+1]`` and the inclinations
            ``values[k, k+2:]`` (a copy).

        Raises
        ------
        ValueError
            If ``k == n - 1``: the last eigenvector carries no angles.
        IndexError
            If `k` is otherwise outside ``[0, n - 2]``.
        """
        if k == self.n - 1:
            raise ValueError(
                f"eigenvector {k} is the last eigenvector, which carries no "
                "angles"
            )
        if not 0 <= k <= self.n - 2:
            raise IndexError(
                f"eigenvector index {k} is out of range [0, {self.n - 2}]"
            )
        return EigenvectorAngles(
            azimuth=float(self.values[k, k + 1]),
            inclinations=self.values[k, k + 2 :].copy(),
        )

    def to_numpy(self) -> NDArray[np.floating]:
        """Return a writable copy of `values`.

        Returns
        -------
        numpy.ndarray, shape (n, n)
            Writable copy of the angles.
        """
        return self.values.copy()

    def __array__(
        self, dtype: DTypeLike | None = None, copy: bool | None = None
    ) -> NDArray[Any]:
        """Return the angles as an array, following NumPy 2's `copy` rules.

        Parameters
        ----------
        dtype : data-type, optional
            Requested dtype.
        copy : bool or None, optional
            True always copies, None copies only if needed, and False never
            copies.

        Returns
        -------
        numpy.ndarray, shape (n, n)
            The angles. Without a copy, this is the read-only `values`.

        Raises
        ------
        ValueError
            If `copy` is False and a copy is needed for `dtype`.
        """
        return np.array(self.values, dtype=dtype, copy=copy)

    def __str__(self) -> str:
        """Return ``str(values)``, so that ``print`` shows the matrix."""
        return str(self.values)

    def __repr__(self) -> str:
        """Return ``OrientationAngleMatrix(<array repr>)``."""
        return f"OrientationAngleMatrix({self.values!r})"


# -----------------------------------------------------------------------------
# Results
# -----------------------------------------------------------------------------


# noinspection PyPep8Naming
@dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class OrientedEigensystem:
    """Result of `orient_eigenvectors`: an eigensystem in an oriented basis.

    The instance is frozen: its fields cannot be reassigned, although the
    arrays they hold are ordinary NumPy arrays. It is built by keyword only,
    and it has no tuple behaviour, so fields are read by name. Equality is
    identity, because a field-wise ``==`` on arrays is ambiguous. The ``or``
    suffix marks the oriented results, `Vor` and `Eor`, as distinct from the
    inputs `V` and `E`.

    Two orientation methods produce it. They are equally valid and serve
    different purposes: ``ARCSIN`` is principally for temporally sequential
    regressions, and ``ARCTAN2`` is for temporally sequential covariance
    analysis. ``ARCTAN2`` is the default.

    Attributes
    ----------
    Vor : numpy.ndarray, shape (n, n)
        Oriented eigenvector matrix. Its columns are sorted in descending
        order of the absolute value of their eigenvalues.
    Eor : numpy.ndarray, shape (n,)
        Eigenvalue vector whose entries are aligned with the columns of
        `Vor`.
    sign_flip_vector : numpy.ndarray, shape (n,)
        Signs (+/-1) applied to the columns of the sorted input eigenvector
        matrix such that `Vor` is oriented. Floats for ``ARCSIN``, integers
        for ``ARCTAN2``.
    orientation_angles : OrientationAngleMatrix
        Givens angles embedded in `Vor`. Row `k` holds the angles of the
        rotation for eigenvector `k`. `generate_oriented_eigenvectors`
        rebuilds `Vor` from them.
    sort_indices : numpy.ndarray of intp, shape (n,)
        Permutation vector such that ``Vsort = V[:, sort_indices]``, where
        `V` is the input eigenvector matrix.
    method : OrientationMethod
        Orientation method that produced this result.
    orient_to_first_orthant : bool
        The flag as passed to `orient_eigenvectors`. It affects only
        ``ARCTAN2``.

    See Also
    --------
    thucyd.eigen.orient_eigenvectors : Produce an `OrientedEigensystem`.
    thucyd.eigen.generate_oriented_eigenvectors : Rebuild `Vor` from
        `orientation_angles`.

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen import (
    ...     OrientationAngleMatrix,
    ...     OrientationMethod,
    ...     OrientedEigensystem,
    ... )
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> result = OrientedEigensystem(
    ...     Vor=np.eye(2),
    ...     Eor=np.array([2.0, 1.0]),
    ...     sign_flip_vector=np.array([1, 1]),
    ...     orientation_angles=OrientationAngleMatrix(np.zeros((2, 2))),
    ...     sort_indices=np.array([0, 1]),
    ...     method=OrientationMethod.ARCTAN2,
    ...     orient_to_first_orthant=False,
    ... )
    >>> result.method is OrientationMethod.ARCTAN2
    True
    >>> result.Eor
    array([2., 1.])
    """

    Vor: EigenvectorMatrix
    Eor: EigenvalueVector
    sign_flip_vector: NDArray[Any]
    orientation_angles: OrientationAngleMatrix
    sort_indices: NDArray[np.intp]
    method: OrientationMethod
    orient_to_first_orthant: bool
