"""Result types of the public eigenanalysis API.

Public results are frozen, keyword-only dataclasses, so that fields can be
added or reordered in later releases without breaking callers.
"""

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

# define API exposure
__all__ = ["OrientedEigensystem"]


# noinspection PyPep8Naming
@dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class OrientedEigensystem:
    """Result of `orient_eigenvectors`: an eigensystem in an oriented basis.

    The instance is frozen: its fields cannot be reassigned, although the
    arrays they hold are ordinary NumPy arrays. It is built by keyword only,
    and it has no tuple behaviour, so fields are read by name. Equality is
    identity, because a field-wise ``==`` on arrays is ambiguous.

    Two orientation methods produce it. They are equally valid and serve
    different purposes: ``"arcsin"`` is principally for temporally
    sequential regressions, and ``"arctan2"`` is for temporally sequential
    covariance analysis.

    Attributes
    ----------
    V : numpy.ndarray, shape (n, n)
        Eigenvector matrix cast into an oriented basis (``Vor`` in 0.x). Its
        columns are sorted in descending order of the absolute value of their
        eigenvalues.
    E : numpy.ndarray, shape (n,)
        Eigenvalue vector whose entries are associated with the columns of
        `V` (``Eor`` in 0.x).
    sign_flips : numpy.ndarray, shape (n,)
        Signs (+/-1) applied to the columns of the sorted input eigenvector
        matrix such that `V` is oriented (``sign_flip_vector`` in 0.x).
        Floats for ``"arcsin"``, integers for ``"arctan2"``.
    angles_matrix : numpy.ndarray, shape (n, n)
        Upper-triangular matrix of the Givens angles embedded in `V`
        (``theta_matrix`` in 0.x). Row `k` holds the angles of the rotation
        for the `k`-th eigenvector. `generate_oriented_eigenvectors` rebuilds
        `V` from it.
    sort_indices : numpy.ndarray of intp, shape (n,)
        Permutation vector such that ``Vsort = V_in[:, sort_indices]``, where
        ``V_in`` is the input eigenvector matrix.
    method : {"arcsin", "arctan2"}
        Orientation method that produced this result.

    See Also
    --------
    thucyd.eigen.orient_eigenvectors : Produce an `OrientedEigensystem`.
    thucyd.eigen.generate_oriented_eigenvectors : Rebuild `V` from
        `angles_matrix`.

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen import OrientedEigensystem
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> result = OrientedEigensystem(
    ...     V=np.eye(2),
    ...     E=np.array([2.0, 1.0]),
    ...     sign_flips=np.array([1.0, 1.0]),
    ...     angles_matrix=np.zeros((2, 2)),
    ...     sort_indices=np.array([0, 1]),
    ...     method="arcsin",
    ... )
    >>> result.method
    'arcsin'
    >>> result.E
    array([2., 1.])
    """

    V: NDArray[np.floating]
    E: NDArray[Any]
    sign_flips: NDArray[Any]
    angles_matrix: NDArray[np.floating]
    sort_indices: NDArray[np.intp]
    method: Literal["arcsin", "arctan2"]
