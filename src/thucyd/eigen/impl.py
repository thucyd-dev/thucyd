"""Reference implementation of consistently oriented eigenvectors.

This module implements the theory of Damask (2020) and Damask (2024): an
eigenvector matrix is oriented with sign flips so that it equals a rotation
of the identity, and the rotation is recorded as an upper-triangular matrix
of Givens angles. It is a reference implementation against which performant
implementations can be compared.

The public functions are `orient_eigenvectors` and
`generate_oriented_eigenvectors`. The remaining functions are helpers for the
two orientation methods (``ARCSIN`` and ``ARCTAN2``), the Givens-rotation
construction and the eigenvalue sort.
"""

from typing import Any

import numpy as np
from numpy.typing import NDArray

from .types import (
    EigenvalueVector,
    EigenvectorMatrix,
    OrientationAngleMatrix,
    OrientationMethod,
    OrientedEigensystem,
    RotationMatrix,
)

# define API exposure
__all__ = [
    "orient_eigenvectors",
    "generate_oriented_eigenvectors",
]


# -----------------------------------------------------------------------------
# Orientation code
# -----------------------------------------------------------------------------


# noinspection SpellCheckingInspection,PyPep8Naming
def orient_eigenvectors(
    V: EigenvectorMatrix,
    E: EigenvalueVector,
    method: OrientationMethod | str = OrientationMethod.ARCTAN2,
    orient_to_first_orthant: bool = False,
) -> OrientedEigensystem:
    r"""Orient an eigenvector matrix to within a rotation of the identity.

    The columns of `V` are first sorted in descending order of the absolute
    value of their eigenvalues in `E`. A diagonal matrix `S` of +/-1 entries
    (reflections) is then found such that ``Vor = Vsort S`` is a rotation `R`
    of the identity. The rotation is recorded as an `OrientationAngleMatrix`
    of Givens angles, from which `generate_oriented_eigenvectors` rebuilds
    `R`. The result is returned as an `OrientedEigensystem`, whose fields are
    read by name.

    Two methods are provided. They are equally valid and serve different
    purposes:

    - `OrientationMethod.ARCSIN` (``"arcsin"``) is principally for
      temporally sequential regressions. All of its angles span
      [-pi/2, pi/2].
    - `OrientationMethod.ARCTAN2` (``"arctan2"``) is for temporally
      sequential covariance analysis. It uses the modified arctan2 method;
      its azimuths span [-pi, pi] and its inclinations [-pi/2, pi/2].

    ``ARCTAN2`` is the default.

    Parameters
    ----------
    V : numpy.ndarray, shape (n, n)
        Eigenvector matrix whose columns are the eigenvectors.
    E : numpy.ndarray, shape (n,)
        Eigenvalue vector whose entries are associated with the columns of
        `V`. It must be a vector.
    method : OrientationMethod or str, default OrientationMethod.ARCTAN2
        Orientation method. A string is coerced with ``OrientationMethod``.
    orient_to_first_orthant : bool, default False
        If True, the first eigenvector is oriented to point into the first
        orthant. It affects only ``ARCTAN2`` and is ignored by ``ARCSIN``;
        it is recorded in the result as passed, for both methods.

    Returns
    -------
    OrientedEigensystem
        The oriented eigenvector matrix ``Vor`` (see Note 1), its eigenvalues
        ``Eor`` (see Note 2), ``sign_flip_vector``, ``orientation_angles``,
        ``sort_indices``, the ``method`` used and ``orient_to_first_orthant``
        as passed. The fields are described in `OrientedEigensystem`.

    Raises
    ------
    ValueError
        If `V` is not 2-D and square, if `E` is not a vector of length
        ``V.shape[0]``, or if `method` is not an `OrientationMethod`.

    See Also
    --------
    OrientedEigensystem : The returned result.
    OrientationMethod : The orientation methods.
    generate_oriented_eigenvectors : Rebuild ``Vor`` from
        ``orientation_angles``.
    thucyd.eigen.impl.orient_eigenvectors_via_arcsin_method :
        The ``ARCSIN`` method.
    thucyd.eigen.impl.orient_eigenvectors_via_modified_arctan2_method :
        The ``ARCTAN2`` method.

    Notes
    -----
    The orientation is performed with reflections and rotations. With `S` the
    diagonal sign-flip matrix and `R` a rotation,

    .. math::

        V_{or} = V_{sort} \, S = R \, I .

    1. The columns of ``Vor`` are ordered such that their associated
       eigenvalues are sorted in descending order of absolute value. The
       absolute value is taken to treat the general case of an input
       Hermitian matrix. For data analysis, SVD yields a positive
       (semi)definite eigensystem, so negative eigenvalues are not attained.
    2. The entries of ``Eor`` are ordered in descending absolute value of the
       input eigenvalue vector `E`. When all eigenvalues are equal, no sort
       is performed.

    ``ARCSIN`` flips each column, as it is reached, so that its diagonal
    pivot is non-negative, then rotates it onto its constituent axis.
    ``ARCTAN2`` rotates without flipping and applies a single reflection to
    the last column only if needed; `orient_to_first_orthant` additionally
    flips the first column so that its first entry is non-negative.

    References
    ----------
    .. [1] Damask, J. (2020), "A consistently oriented basis for
       eigenanalysis", *International Journal of Data Science and Analytics*,
       doi:10.1007/s41060-020-00227-z.
    .. [2] Damask, J. (2024), "A consistently oriented basis for
       eigenanalysis: improved directional statistics", *International
       Journal of Data Science and Analytics*, doi:10.1007/s41060-024-00570-5
       (preprint arXiv:2402.08139).

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen import OrientationMethod, orient_eigenvectors
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> V = np.array([[-0.6, 0.8], [-0.8, -0.6]])
    >>> E = np.array([2.0, 1.0])

    The default ``ARCTAN2`` method keeps `V` as is, since it is already a
    rotation, and its azimuth lies in [-pi, pi]:

    >>> result = orient_eigenvectors(V, E)
    >>> result.method
    <OrientationMethod.ARCTAN2: 'arctan2'>
    >>> result.sign_flip_vector
    array([1, 1])
    >>> result.orientation_angles.eigenvector_angles(0).azimuth
    -2.214297435588181

    The ``ARCSIN`` method flips both columns, and its angle lies in
    [-pi/2, pi/2]:

    >>> result = orient_eigenvectors(V, E, method=OrientationMethod.ARCSIN)
    >>> result.Vor
    array([[ 0.6, -0.8],
           [ 0.8,  0.6]])
    >>> result.sign_flip_vector
    array([-1., -1.])
    >>> print(result.orientation_angles)
    [[0.     0.9273]
     [0.     0.    ]]
    """
    # validate the inputs at the public boundary
    V = np.asarray(V)
    E = np.asarray(E)
    if V.ndim != 2 or V.shape[0] != V.shape[1]:
        raise ValueError(
            f"V must be a 2-D square eigenvector matrix, got shape {V.shape}"
        )
    if E.ndim != 1:
        raise ValueError(
            "E must be a vector of eigenvalues with shape "
            f"({V.shape[0]},), got shape {E.shape}"
        )
    if E.shape[0] != V.shape[0]:
        raise ValueError(
            f"E has {E.shape[0]} eigenvalues but V has {V.shape[0]} "
            "eigenvectors; their lengths must match"
        )
    try:
        method = OrientationMethod(method)
    except ValueError:
        valid = ", ".join(repr(m.value) for m in OrientationMethod)
        raise ValueError(
            f"Unknown method {method!r}; must be one of {valid}"
        ) from None

    # the two methods differ only in the dtype of their sign flips
    result: tuple[
        NDArray[np.floating],
        NDArray[Any],
        NDArray[Any],
        NDArray[np.floating],
        NDArray[np.intp],
    ]
    if method is OrientationMethod.ARCSIN:
        result = orient_eigenvectors_via_arcsin_method(V, E)
    else:
        result = orient_eigenvectors_via_modified_arctan2_method(
            V, E, orient_to_first_orthant=orient_to_first_orthant
        )

    # name the internal tuple's entries
    Vor, Eor, sign_flip_vector, theta_matrix, sort_indices = result
    return OrientedEigensystem(
        Vor=Vor,
        Eor=Eor,
        sign_flip_vector=sign_flip_vector,
        orientation_angles=OrientationAngleMatrix(theta_matrix),
        sort_indices=sort_indices,
        method=method,
        orient_to_first_orthant=orient_to_first_orthant,
    )


# noinspection SpellCheckingInspection,PyPep8Naming
def orient_eigenvectors_via_modified_arctan2_method(
    V: NDArray[np.floating],
    E: NDArray[Any],
    orient_to_first_orthant: bool = False,
) -> tuple[
    NDArray[np.floating],
    NDArray[Any],
    NDArray[np.int_],
    NDArray[np.floating],
    NDArray[np.intp],
]:
    """Orient an eigenvector matrix with the modified arctan2 method.

    This method is for temporally sequential covariance analysis. It is as
    valid as the arcsin method, which is principally for temporally
    sequential regressions. Its angles span [-pi, pi]. The columns of `V`
    are sorted by descending absolute eigenvalue, then each subspace is
    reduced by one dimension with a Givens rotation cascade, without
    flipping signs along the way. Only the last, irreducible column is
    reflected, if needed, so that `Vor` is a rotation.

    Parameters
    ----------
    V : numpy.ndarray, shape (n, n)
        Eigenvector matrix whose columns are the eigenvectors.
    E : numpy.ndarray, shape (n,)
        Eigenvalue vector whose entries are associated with the columns of
        `V`.
    orient_to_first_orthant : bool, default False
        If True, the first eigenvector is flipped, if needed, so that it
        points into the first orthant.

    Returns
    -------
    Vor : numpy.ndarray, shape (n, n)
        Eigenvector matrix cast into an oriented basis.
    Eor : numpy.ndarray, shape (n,)
        Eigenvalue vector whose entries are associated with the columns of
        `Vor`.
    sign_flip_vector : numpy.ndarray of int, shape (n,)
        Signs (+/-1) applied to the columns of the sorted `V` such that `Vor`
        is oriented.
    theta_matrix : numpy.ndarray, shape (n, n)
        Upper-triangular matrix of angles embedded in `Vor` with respect to
        the constituent basis in which the sorted `V` is materialized.
    sort_indices : numpy.ndarray, shape (n,)
        Permutation vector such that ``Vsort = V[:, sort_indices]``.

    See Also
    --------
    orient_eigenvectors : Public entry point that selects the method.
    orient_eigenvectors_via_arcsin_method : The ``"arcsin"`` method.
    generate_oriented_eigenvectors : Rebuild `Vor` from `theta_matrix`.
    solve_rotation_angles_in_subdimension_via_arctan2 : Angle solver.
    """
    # To begin, sort (V, E) by descending absolute-value of eigenvalues in E.
    Vsort, Esort, sort_indices = sort_eigenvectors(V, E)

    # make a copy for local work
    Vwork = Vsort.copy()

    # pick off full dimension
    full_dim = Vwork.shape[0]

    # initialize storage matrix for angles
    angles_matrix = np.zeros(Vwork.shape, dtype=float)

    # initialize sign-flip vector
    sign_flip_vector = np.ones(full_dim, dtype=int)

    # create scan array of cursors as they range [0: full-dim)
    cursors = np.arange(full_dim)

    # orient the first mode into the first orthant, if requested
    cursor = 0
    if orient_to_first_orthant:
        sign_flip_vector[cursor] = 1 if Vwork[cursor, cursor] >= 0.0 else -1
        Vwork[:, cursor] *= sign_flip_vector[cursor]

    # iterate over all reducible dimensions
    for cursor in cursors[:-1]:
        # reduce the subspace dimension by 1 using a rotation matrix
        Vwork, angles_col = reduce_dimension_by_one(full_dim, cursor, Vwork)

        # persist the angles in an upper triangular matrix
        angles_matrix[cursor, :] = angles_col.T

    # for the last, irreducible dimension, flip the sign if necessary
    if Vwork[-1, -1] < 0.0:
        sign_flip_vector[-1] = -1

    # calculate Vor, the right-handed basis for Vsort
    Vor = Vsort.dot(np.diag(sign_flip_vector))

    # return work performed by this function
    return Vor, Esort, sign_flip_vector, angles_matrix, sort_indices


# noinspection SpellCheckingInspection,PyPep8Naming
def orient_eigenvectors_via_arcsin_method(
    V: NDArray[np.floating], E: NDArray[Any]
) -> tuple[
    NDArray[np.floating],
    NDArray[Any],
    NDArray[np.float64],
    NDArray[np.floating],
    NDArray[np.intp],
]:
    """Orient an eigenvector matrix with the arcsin method.

    This method is principally for temporally sequential regressions. Its
    angles span [-pi/2, pi/2]. The columns of `V` are sorted by descending
    absolute eigenvalue. Then, column by column, the sign of the column is
    flipped, if needed, so that its diagonal pivot is non-negative, and the
    subspace is reduced by one dimension with a Givens rotation cascade.

    Parameters
    ----------
    V : numpy.ndarray, shape (n, n)
        Eigenvector matrix whose columns are the eigenvectors.
    E : numpy.ndarray, shape (n,)
        Eigenvalue vector whose entries are associated with the columns of
        `V`.

    Returns
    -------
    Vor : numpy.ndarray, shape (n, n)
        Eigenvector matrix cast into an oriented basis.
    Eor : numpy.ndarray, shape (n,)
        Eigenvalue vector whose entries are associated with the columns of
        `Vor`.
    sign_flip_vector : numpy.ndarray of float, shape (n,)
        Signs (+/-1.0) applied to the columns of the sorted `V` such that
        `Vor` is oriented.
    theta_matrix : numpy.ndarray, shape (n, n)
        Upper-triangular matrix of angles embedded in `Vor` with respect to
        the constituent basis in which the sorted `V` is materialized.
    sort_indices : numpy.ndarray, shape (n,)
        Permutation vector such that ``Vsort = V[:, sort_indices]``.

    See Also
    --------
    orient_eigenvectors : Public entry point that selects the method.
    orient_eigenvectors_via_modified_arctan2_method : The ``"arctan2"`` method.
    generate_oriented_eigenvectors : Rebuild `Vor` from `theta_matrix`.

    Notes
    -----
    Because each pivot is made non-negative before its subspace is reduced,
    the first angle of each row, computed with ``arctan2``, falls in
    [-pi/2, pi/2] like the others.
    """
    # To begin, sort (V, E) by descending absolute-value of eigenvalues in E.
    Vsort, Esort, sort_indices = sort_eigenvectors(V, E)

    # make a copy for local work
    Vwork = Vsort.copy()

    # pick off full dimension
    full_dim = Vwork.shape[0]

    # initialize storage matrix for angles
    angles_matrix = np.zeros(Vwork.shape)

    # initialize sign-flip vectory
    sign_flip_vector = np.zeros(full_dim)

    # create scan array of cursors as they range [0: full-dim)
    cursors = np.arange(full_dim)

    # iterate from the full dimension down to R^1
    for cursor in cursors:
        # eval sign flip
        sign_flip_vector[cursor] = 1.0 if Vwork[cursor, cursor] >= 0.0 else -1.0

        # apply the flip to the cursor column in Vsort
        Vwork[:, cursor] *= sign_flip_vector[cursor]

        # reduce the subspace dimension by one using a rotation matrix
        Vwork, angles_col = reduce_dimension_by_one(full_dim, cursor, Vwork)

        # persist the angles in an upper triangular matrix
        angles_matrix[cursor, :] = angles_col.T

    # calculate Vor, the right-handed basis for Vsort
    Vor = Vsort.dot(np.diag(sign_flip_vector))

    # return work performed by this function
    return Vor, Esort, sign_flip_vector, angles_matrix, sort_indices


# noinspection SpellCheckingInspection,PyPep8Naming
def reduce_dimension_by_one(
    full_dim: int, cursor: int, Vwork: NDArray[np.floating]
) -> tuple[NDArray[np.floating], NDArray[np.floating]]:
    """Rotate the current subspace of `Vwork` onto its constituent axis.

    `Vwork` is transformed so that a 1 appears on the diagonal pivot pointed
    to by `cursor`, which reduces the nonaligned dimension of `Vwork` by one.
    When the space is irreducible through rotation, that is, when `cursor`
    points to the lower-right diagonal element, `Vwork` is returned unchanged
    with a vector of zero angles.

    Parameters
    ----------
    full_dim : int
        The dimension of the full space, quoted in base(1) style.
    cursor : int
        Pointer to the lower-right subspace embedded in R^full_dim, quoted in
        base(0) style.
    Vwork : numpy.ndarray, shape (full_dim, full_dim)
        Current workspace matrix such that the upper-left pivots outside the
        current subspace are 1, while the lower-right subspace itself remains
        (almost surely) unaligned to the constituent basis.

    Returns
    -------
    Vwork : numpy.ndarray, shape (full_dim, full_dim)
        Updated workspace matrix.
    angles_col : numpy.ndarray, shape (full_dim,)
        Givens rotation angles applied to the input `Vwork`.

    See Also
    --------
    solve_rotation_angles_in_subdimension_via_arctan2 : Angle solver.
    construct_subspace_rotation_matrix : Build the rotation from the angles.

    Notes
    -----
    The rotation matrix ``R.T`` is applied such that the current subspace
    dimension of `Vwork` is reduced by one. In block form::

                -            -     -            -
                | 1          |     | 1          |
         R.T x  |    *  *  * |  =  |    1       |
                |    *  *  * |     |       *  * |
                |    *  *  * |     |       *  * |
                -            -     -            -

    When `Vwork` is irreducible via rotation, the matrix looks like::

            -                  -
            | 1                |
            |    1             |
            |       ...        |
            |           +/- 1  |
            -                  -

    The sign of the lower-right diagonal element equals ``det(V)``, where `V`
    is the original matrix of eigenvectors. Reorienting this last signed
    value requires a reflection, which is handled by the caller.
    """
    # irreducible subspace
    if cursor == full_dim - 1:
        angles_col: NDArray[np.floating] = np.zeros(full_dim)
        return Vwork, angles_col

    # reducible subspace
    # solve for rotation angles
    angles_col = solve_rotation_angles_in_subdimension_via_arctan2(
        full_dim, cursor, Vwork[:, cursor]
    )

    # construct subspace rotation matrix via a cascade of Givens rotations
    R = construct_subspace_rotation_matrix(full_dim, cursor, angles_col)

    # Apply R.T to reduce the non-identity subspace by one dimension.
    Vwork = R.T.dot(Vwork)

    # return
    return Vwork, angles_col


# noinspection SpellCheckingInspection,PyPep8Naming
def solve_rotation_angles_in_subdimension_via_arctan2(
    full_dim: int, cursor: int, Vcol: NDArray[np.floating]
) -> NDArray[np.floating]:
    r"""Solve for the Givens angles embedded in a column via modified arctan2.

    A sequence of Givens rotations is calculated that rotates a unit vector
    pointing along the constituent axis selected by `cursor` into the input
    `Vcol`. When the subspace is irreducible, a vector of zeros is returned.
    Both orientation methods use this solver.

    Parameters
    ----------
    full_dim : int
        The dimension of the full space, quoted in base(1) style.
    cursor : int
        Pointer to the lower-right subspace embedded in R^full_dim, quoted in
        base(0) style.
    Vcol : numpy.ndarray, shape (full_dim,)
        Column whose elements at and below `cursor` are matched by the
        rotation sequence.

    Returns
    -------
    angles_col : numpy.ndarray, shape (full_dim,)
        Rotation angles, indexed by the row of the lower sine entry of each
        Givens rotation. Entries at and above `cursor` are zero.

    See Also
    --------
    solve_rotation_angles_in_subdimension_via_arcsin : The arcsin recursion.

    Notes
    -----
    The recursion solves for angles theta_2, theta_3, ... such that::

        -          -     -    -
        | c2 c3 c4 |     | v1 |  <-- sub-cursor-tail
        | s2 c3 c4 |  =  | v2 |  <-- sub-cursor-head
        |   s3 c4  |     | v3 |
        |    s4    |     | v4 |
        -          -     -    -

    where ``{s|c}k = {sin|cos}(theta_k)``. The modified arctan2 method is

    .. math::

        \theta_2 &= \operatorname{arctan2}(v_2, v_1)
            && \text{major angle} \\
        \theta_3 &= \operatorname{arctan2}(v_3 |\sin\theta_2|, |v_2|)
            && \text{minor angle} \\
        \theta_4 &= \operatorname{arctan2}(v_4 |\sin\theta_3|, |v_3|)
            && \text{minor angle}

    In the presence of sparsity, where `Vcol` contains one or more zeros,
    the tail sub-cursor is advanced carefully so that it always points to a
    nonzero element. The fast path skips this concern when `Vcol` is dense,
    and the slow path deals with the indexing otherwise.

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen.impl import (
    ...     solve_rotation_angles_in_subdimension_via_arctan2,
    ... )
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> Vcol = np.array([0.6, 0.8, 0.0])
    >>> solve_rotation_angles_in_subdimension_via_arctan2(3, 0, Vcol)
    array([0.    , 0.9273, 0.    ])
    """
    # irreducible subspace
    if cursor == full_dim - 1:
        return np.zeros(full_dim)

    # create scan array of sub-cursors as they range [cursor + 1: full-dim)
    sub_cursors = np.arange(cursor, full_dim)

    # prepare for the recursion
    angles_work = np.zeros(full_dim)

    # first angle may sweep a major arc
    sub_cursor_tail = sub_cursors[0]
    sub_cursor_head = sub_cursors[1]
    angles_work[sub_cursor_head] = np.arctan2(
        Vcol[sub_cursor_head], Vcol[sub_cursor_tail]
    )

    # split code path based on whether `Vcol` contains ~zero-value elements
    eps_value = np.finfo(np.float64).eps
    if np.all(np.abs(Vcol[1:]) > eps_value):  # fast path
        # remaining angles sweep minor arcs
        for sub_cursor_head in sub_cursors[2:]:
            sub_cursor_tail = sub_cursor_head - 1
            angles_work[sub_cursor_head] = np.arctan2(
                Vcol[sub_cursor_head]
                * np.abs(np.sin(angles_work[sub_cursor_tail])),
                np.abs(Vcol[sub_cursor_tail]),
            )

    else:  # slow path
        # remaining angles sweep minor arcs
        for sub_cursor_head in sub_cursors[2:]:
            # advance the tail cursor if possible
            if np.abs(Vcol[sub_cursor_head - 1]) > eps_value:
                sub_cursor_tail = sub_cursor_head - 1

            # compute theta value
            if np.abs(Vcol[sub_cursor_head]) > eps_value:  # general case
                if sub_cursor_tail > 0:  # general case
                    arctan2_val = np.arctan2(
                        Vcol[sub_cursor_head]
                        * np.abs(np.sin(angles_work[sub_cursor_tail])),
                        np.abs(Vcol[sub_cursor_tail]),
                    )
                else:  # special case to account for all cosines in first row
                    arctan2_val = np.arctan2(
                        Vcol[sub_cursor_head],
                        np.abs(Vcol[sub_cursor_tail]),
                    )

            else:  # when head points to a zero, theta == 0
                arctan2_val = 0.0

            # record
            angles_work[sub_cursor_head] = arctan2_val

    # return work angles
    return angles_work


# noinspection SpellCheckingInspection,PyPep8Naming
def solve_rotation_angles_in_subdimension_via_arcsin(
    full_dim: int, cursor: int, Vcol: NDArray[np.floating]
) -> NDArray[np.floating]:
    """Solve for the Givens angles embedded in a column via arcsin.

    The recursion calculates the angles needed to rotate a unit vector
    pointing along the `cursor` axis, within `full_dim`, into the input
    `Vcol`, that is, to rotate the principal axis of a subdimension onto an
    axis of its constituent basis. The orientation methods in this module use
    `solve_rotation_angles_in_subdimension_via_arctan2` instead; this solver
    is kept as a reference.

    Parameters
    ----------
    full_dim : int
        The dimension of the full space, quoted in base(1) style.
    cursor : int
        Pointer to the lower-right subspace embedded in R^full_dim, quoted in
        base(0) style.
    Vcol : numpy.ndarray, shape (full_dim,)
        Column whose elements at and below `cursor` are matched by the
        rotation sequence.

    Returns
    -------
    angles_col : numpy.ndarray, shape (full_dim,)
        Rotation angles, indexed by the row of the lower sine entry of each
        Givens rotation. Entries at and above `cursor` are zero.

    See Also
    --------
    solve_rotation_angles_in_subdimension_via_arctan2 : The solver in use.

    Notes
    -----
    The recursion solves for angles theta_2, theta_3, ... such that::

        -          -     -    -
        | c2 c3 c4 |     | v1 |
        | s2 c3 c4 |  =  | v2 |,  {s|c}k = {sin|cos}(theta_k)
        |   s3 c4  |     | v3 |
        |    s4    |     | v4 |
        -          -     -    -

    The arcsin recursion equations are implemented because they have better
    edge-case properties than the arctan recursion.
    """
    # create scan array of sub-cursors as they range [cursor + 1: full-dim)
    sub_cursors = np.arange(cursor + 1, full_dim)

    # prepare for the recursion
    angles_work = np.zeros(full_dim + 1)
    r = 1.0

    # iterate over rows in subspace to calculate full 2-pi angles
    for sub_cursor in sub_cursors[::-1]:
        y = Vcol[sub_cursor]
        r *= np.cos(angles_work[sub_cursor + 1])

        angles_work[sub_cursor] = np.arcsin(y / r) if r != 0.0 else 0.0

    # return work angles sized to full_dim
    return angles_work[:full_dim]


# noinspection SpellCheckingInspection,PyPep8Naming
def construct_subspace_rotation_matrix(
    full_dim: int, cursor: int, angles_col: NDArray[np.floating]
) -> NDArray[np.floating]:
    """Build the rotation for a subspace as a cascade of Givens rotations.

    Parameters
    ----------
    full_dim : int
        The dimension of the full space, quoted in base(1) style.
    cursor : int
        Pointer to the lower-right subspace embedded in R^full_dim, quoted in
        base(0) style.
    angles_col : numpy.ndarray, shape (full_dim,)
        Rotation angles in the current subspace, typically one row of the
        orientation angle matrix.

    Returns
    -------
    R : numpy.ndarray, shape (full_dim, full_dim)
        Rotation matrix that is a cascade of Givens rotations.

    See Also
    --------
    make_givens_rotation_matrix_in_subspace : One elemental rotation.

    Notes
    -----
    For ``full_dim = 4`` and ``cursor = 1``, the cascade is::

        -            --            -     -            -
        | 1          || 1          |     | 1          |
        |   c  -s    ||   c     -s |  =  |    *  *  * |
        |   s   c    ||      1     |     |    *  *  * |
        |          1 ||   s      c |     |    *  *  * |
        -            --            -     -            -
              ^              ^
          theta_2,3     theta_2,4               R
    """
    # initialize R
    R = np.eye(full_dim)

    # create scan array of sub-cursors as they range [cursor + 1: full-dim)
    sub_cursors = np.arange(cursor + 1, full_dim)

    # iterate over angles (reverse order), build a Givens matrix, and apply
    for sub_cursor in sub_cursors[::-1]:
        # noinspection PyUnresolvedReferences
        R = make_givens_rotation_matrix_in_subspace(
            full_dim, cursor, sub_cursor, angles_col[sub_cursor]
        ).dot(R)

    # return the rotation matrix
    return R


# noinspection SpellCheckingInspection,PyPep8Naming
def make_givens_rotation_matrix_in_subspace(
    full_dim: int, cursor: int, sub_cursor: int, theta: float
) -> NDArray[np.floating]:
    """Make a Givens rotation matrix in the (cursor, sub_cursor) plane.

    Parameters
    ----------
    full_dim : int
        The dimension of the full space, quoted in base(1) style.
    cursor : int
        Pointer to the lower-right subspace embedded in R^full_dim, quoted in
        base(0) style. Pivot position of the upper cos(.) entry.
    sub_cursor : int
        Pivot position of the lower cos(.) entry.
    theta : float
        Rotation angle.

    Returns
    -------
    R : numpy.ndarray, shape (full_dim, full_dim)
        Givens rotation matrix.

    Notes
    -----
    For ``full_dim = 4``, ``cursor = 1`` and ``sub_cursor = 3``::

                -          -
                | 1        |
            R = |   c   -s |
                |     1    |
                |   s    c |
                -          -
                    ^    ^
                    |    |
                 cursor  |
                    sub-cursor

    It is up to the caller to validate the `cursor` and `sub_cursor` indexing
    into `R`.

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen.impl import make_givens_rotation_matrix_in_subspace
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> make_givens_rotation_matrix_in_subspace(3, 0, 2, np.pi / 2)
    array([[ 0.,  0., -1.],
           [ 0.,  1.,  0.],
           [ 1.,  0.,  0.]])
    """
    # eval trig
    c = np.cos(theta)
    s = np.sin(theta)

    # construct Givens rotation matrix
    R = np.eye(full_dim)

    R[cursor, cursor] = c
    R[cursor, sub_cursor] = -s
    R[sub_cursor, cursor] = s
    R[sub_cursor, sub_cursor] = c

    # return
    return R


# noinspection SpellCheckingInspection,PyPep8Naming
def sort_eigenvectors(
    V: NDArray[np.floating], E: NDArray[Any], atol: float = 1e-6
) -> tuple[NDArray[np.floating], NDArray[Any], NDArray[np.intp]]:
    """Sort eigenvectors by descending absolute value of their eigenvalues.

    The columns of `V` are sorted such that their corresponding eigenvalues
    appear in decreasing order of absolute value. In the special case that
    all eigenvalues are equal, within `atol`, no sort is performed.

    Parameters
    ----------
    V : numpy.ndarray, shape (n, n)
        Original eigenvector matrix.
    E : numpy.ndarray, shape (n,)
        Original eigenvalue vector.
    atol : float, default 1e-6
        Absolute tolerance when comparing eigenvalues.

    Returns
    -------
    Vsort : numpy.ndarray, shape (n, n)
        ``V[:, sort_indices]``.
    Esort : numpy.ndarray, shape (n,)
        ``E[sort_indices]``.
    sort_indices : numpy.ndarray, shape (n,)
        Result of ``argsort`` on ``abs(E)``, in descending order.

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen.impl import sort_eigenvectors
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> Vsort, Esort, sort_indices = sort_eigenvectors(
    ...     np.eye(3), np.array([1.0, -3.0, 2.0])
    ... )
    >>> Esort
    array([-3.,  2.,  1.])
    >>> sort_indices
    array([1, 2, 0])
    """
    # special case when all eigenvalues are equal
    if np.all(np.isclose(E, E[0] * np.ones_like(E), atol=atol)):
        sort_indices = np.arange(E.shape[0])
        return V, E, sort_indices

    # otherwise, argsort the absolute values of e_vector in descending order
    sort_indices = np.argsort(np.fabs(E))[::-1]

    # sort V and E based on sort_indices
    Vsort = V[:, sort_indices]
    Esort = E[sort_indices]

    # return
    return Vsort, Esort, sort_indices


# -----------------------------------------------------------------------------
# Rotation generator code
# -----------------------------------------------------------------------------


# noinspection SpellCheckingInspection,PyPep8Naming
def generate_oriented_eigenvectors(
    orientation_angles: OrientationAngleMatrix | NDArray[np.floating],
    kth_eigenvector: int | None = None,
) -> RotationMatrix:
    r"""Rebuild the oriented eigenvector matrix from its rotation angles.

    `orient_eigenvectors` consumes an eigenvector matrix `V` that is not
    necessarily oriented and returns an `OrientedEigensystem` whose ``Vor``
    field is its oriented counterpart and whose ``orientation_angles`` field
    holds the rotation angles. This function consumes those angles instead
    of `V` and produces the rotation `R`, which equals `Vor`. Given
    `kth_eigenvector`, it produces only the rotation `R_k` for that
    eigenvector. The natural call is
    ``generate_oriented_eigenvectors(result.orientation_angles)``.

    Parameters
    ----------
    orientation_angles : OrientationAngleMatrix or numpy.ndarray, shape (n, n)
        Upper-triangular matrix of Givens angles, as returned in the
        ``orientation_angles`` field of the `OrientedEigensystem` from
        `orient_eigenvectors`, or the same angles as a plain array. It is
        converted with ``np.asarray``.
    kth_eigenvector : int or None, default None
        If None, build the full rotation `R`. Otherwise, a base(1) index of
        the eigenvector whose rotation `R_k` is built: `R_k` rotates the
        `k`-th constituent axis into that eigenvector.

    Returns
    -------
    R : numpy.ndarray, shape (n, n)
        The rotation matrix `R`, or `R_k` if `kth_eigenvector` is given.

    See Also
    --------
    orient_eigenvectors : Compute `Vor` and `orientation_angles` from `V`.
    thucyd.eigen.OrientedEigensystem : The result of `orient_eigenvectors`.
    thucyd.eigen.OrientationAngleMatrix : The layout of the angles.
    thucyd.eigen.impl.orient_eigenvectors_via_arcsin_method :
        The ``ARCSIN`` method.
    thucyd.eigen.impl.orient_eigenvectors_via_modified_arctan2_method :
        The ``ARCTAN2`` method.

    Notes
    -----
    Recall that

    .. math::

        V_{or} = V S = R \tag{1}

    where `S` is a diagonal matrix with +/-1 entries and `R` is a rotation
    matrix. `orient_eigenvectors` computes ``V S`` while this function
    computes `R`. For the constituent basis `I`, the identity matrix, `R`
    rotates `I` into `Vor`,

    .. math::

        V_{or} = R \, I , \tag{2}

    so `R` is the rotation that brings `I` into alignment with `Vor`.

    `R` is itself a cascade of rotations, one for each eigenvector,

    .. math::

        R = R_1 R_2 \cdots R_n , \tag{3}

    and each `R_k` is a cascade of elemental Givens rotations. In
    :math:`\mathbb{R}^4`, the rotation for the first eigenvector is

    .. math::

        R_1(\theta_{12}, \theta_{13}, \theta_{14}) =
            R_{12}(\theta_{12}) \, R_{13}(\theta_{13}) \, R_{14}(\theta_{14}) .
        \tag{4}

    The angles are read from `orientation_angles`, whose `k`-th row holds
    the angles of `R_k`:

    .. math::

        \begin{pmatrix}
            0 & \theta_{12} & \theta_{13} & \theta_{14} \\
              & 0           & \theta_{23} & \theta_{24} \\
              &             & 0           & \theta_{34} \\
              &             &             & 0
        \end{pmatrix}

    The full dimension `n` of the space is inferred from the shape of
    `orientation_angles`.

    References
    ----------
    .. [1] Damask, J. (2020), "A consistently oriented basis for
       eigenanalysis", *International Journal of Data Science and Analytics*,
       doi:10.1007/s41060-020-00227-z.
    .. [2] Damask, J. (2024), "A consistently oriented basis for
       eigenanalysis: improved directional statistics", *International
       Journal of Data Science and Analytics*, doi:10.1007/s41060-024-00570-5
       (preprint arXiv:2402.08139).

    Examples
    --------
    >>> import numpy as np
    >>> from thucyd.eigen import (
    ...     generate_oriented_eigenvectors,
    ...     orient_eigenvectors,
    ... )
    >>> np.set_printoptions(precision=4, suppress=True)
    >>> V = np.array([[-0.6, 0.8], [-0.8, -0.6]])
    >>> E = np.array([2.0, 1.0])
    >>> result = orient_eigenvectors(V, E)
    >>> R = generate_oriented_eigenvectors(result.orientation_angles)
    >>> R
    array([[-0.6,  0.8],
           [-0.8, -0.6]])
    >>> bool(np.allclose(R, result.Vor))
    True
    """
    # accept the class or a plain array
    angles_matrix = np.asarray(orientation_angles)

    # initialize
    full_dim = angles_matrix.shape[0]

    # evaluate (4) from the notes above: R_k alone
    if kth_eigenvector is not None:
        # conform to function interface
        cursor = kth_eigenvector - 1
        angles_col = angles_matrix[cursor, :].T

        R = construct_subspace_rotation_matrix(full_dim, cursor, angles_col)

    # evaluate (3) from the notes above: R = R_1 R_2 ... R_n
    else:
        # initialize
        R = np.eye(full_dim)

        # create scan array across all dimensions
        cursors = np.arange(full_dim)

        # iterate over cursors
        for cursor in cursors:
            # conform to function interface
            angles_col = angles_matrix[cursor, :].T

            # build R_k.dot(R_(k+1))
            R = R.dot(
                construct_subspace_rotation_matrix(full_dim, cursor, angles_col)
            )

    # return
    return R
