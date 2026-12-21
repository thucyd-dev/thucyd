"""
-------------------------------------------------------------------------------

Unit tests for the .types module of thucyd.eigen: OrientedEigensystem,
which orient_eigenvectors returns, OrientationMethod, OrientationAngleMatrix
and EigenvectorAngles.

-------------------------------------------------------------------------------
"""

import dataclasses

import numpy as np
import pytest

from thucyd.eigen import (
    EigenvectorAngles,
    OrientationAngleMatrix,
    OrientationMethod,
    OrientedEigensystem,
    generate_oriented_eigenvectors,
    impl,
    orient_eigenvectors,
)

FIELDS = (
    "Vor",
    "Eor",
    "sign_flip_vector",
    "orientation_angles",
    "sort_indices",
)
ALL_FIELDS = (*FIELDS, "method", "orient_to_first_orthant")

INTERNAL_METHODS = {
    "arcsin": impl.orient_eigenvectors_via_arcsin_method,
    "arctan2": impl.orient_eigenvectors_via_modified_arctan2_method,
}


@pytest.fixture
def eigensystem() -> tuple[np.ndarray, np.ndarray]:
    """a seeded, unsorted and not oriented eigensystem in 5 dimensions"""
    np.random.seed(13)
    A = np.random.randn(5, 5)
    E, V = np.linalg.eigh(A.dot(A.T))
    return V, E


@pytest.fixture
def result() -> OrientedEigensystem:
    """a small OrientedEigensystem"""
    return orient_eigenvectors(np.eye(3), np.arange(3)[::-1])


@pytest.mark.parametrize("method", ["arcsin", "arctan2"])
def test_orient_eigenvectors_returns_oriented_eigensystem(method):
    response = orient_eigenvectors(np.eye(3), np.arange(3)[::-1], method=method)

    assert isinstance(response, OrientedEigensystem)


@pytest.mark.parametrize("method", ["arcsin", "arctan2"])
def test_orient_eigenvectors_fields_equal_internal_tuple(method, eigensystem):
    V, E = eigensystem

    response = orient_eigenvectors(V, E, method=method)
    answer = INTERNAL_METHODS[method](V, E)

    assert len(answer) == len(FIELDS)
    for field, expected in zip(FIELDS, answer, strict=True):
        np.testing.assert_array_equal(
            np.asarray(getattr(response, field)), expected, err_msg=field
        )


@pytest.mark.parametrize("method", ["arcsin", "arctan2"])
def test_orient_eigenvectors_records_method(method, eigensystem):
    V, E = eigensystem

    response = orient_eigenvectors(V, E, method=method)

    assert response.method is OrientationMethod(method)


@pytest.mark.parametrize("field", ALL_FIELDS)
def test_oriented_eigensystem_is_frozen(field, result):
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(result, field, None)


def test_oriented_eigensystem_is_keyword_only(result):
    values = [getattr(result, field) for field in ALL_FIELDS]

    with pytest.raises(TypeError):
        OrientedEigensystem(*values)


def test_oriented_eigensystem_has_slots_and_no_dict(result):
    assert not hasattr(result, "__dict__")
    with pytest.raises((AttributeError, TypeError)):
        result.not_a_field = 1  # type: ignore[attr-defined]


def test_oriented_eigensystem_is_not_a_tuple(result):
    with pytest.raises(TypeError):
        iter(result)  # type: ignore[call-overload]
    with pytest.raises(TypeError):
        result[0]  # type: ignore[index]


def test_oriented_eigensystem_equality_is_identity(result):
    copy = dataclasses.replace(result)

    assert result == result
    assert result != copy


def test_oriented_eigensystem_field_order():
    names = tuple(f.name for f in dataclasses.fields(OrientedEigensystem))

    assert names == ALL_FIELDS


def test_oriented_eigensystem_is_exported():
    import thucyd.eigen

    assert "OrientedEigensystem" in thucyd.eigen.__all__
    assert thucyd.eigen.OrientedEigensystem is OrientedEigensystem


# -----------------------------------------------------------------------------
# OrientationMethod
# -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "member"),
    [
        pytest.param("arcsin", OrientationMethod.ARCSIN, id="arcsin"),
        pytest.param("arctan2", OrientationMethod.ARCTAN2, id="arctan2"),
    ],
)
def test_orientation_method_coerces_and_equals_its_string(value, member):
    assert OrientationMethod(value) is member
    assert member == value


def test_orientation_method_members():
    assert [m.value for m in OrientationMethod] == ["arcsin", "arctan2"]


# -----------------------------------------------------------------------------
# OrientationAngleMatrix
# -----------------------------------------------------------------------------


def _upper(n: int) -> np.ndarray:
    """a strictly upper-triangular matrix with distinct nonzero angles"""
    return np.triu(np.arange(1.0, n * n + 1).reshape(n, n), k=1) / 100.0


@pytest.mark.parametrize(
    "values",
    [
        pytest.param(np.zeros(3), id="1-D"),
        pytest.param(np.zeros((2, 3)), id="non-square"),
        pytest.param(np.zeros((2, 2, 2)), id="3-D"),
    ],
)
def test_orientation_angle_matrix_rejects_non_square(values):
    with pytest.raises(ValueError, match="2-D square"):
        OrientationAngleMatrix(values)


@pytest.mark.parametrize(
    "position",
    [pytest.param((1, 1), id="diagonal"), pytest.param((2, 0), id="below")],
)
def test_orientation_angle_matrix_rejects_lower_entries(position):
    values = _upper(3)
    values[position] = 0.1

    with pytest.raises(ValueError, match="strictly upper triangular"):
        OrientationAngleMatrix(values)


def test_orientation_angle_matrix_values_are_a_read_only_copy():
    source = _upper(4)
    m = OrientationAngleMatrix(source)

    assert not m.values.flags.writeable
    with pytest.raises(ValueError, match="read-only"):
        m.values[0, 1] = 1.0
    source[0, 1] = 9.0
    assert m.values[0, 1] == pytest.approx(0.02)


def test_orientation_angle_matrix_is_frozen():
    m = OrientationAngleMatrix(_upper(3))

    with pytest.raises(dataclasses.FrozenInstanceError):
        m.values = np.zeros((3, 3))  # type: ignore[misc]


def test_orientation_angle_matrix_to_numpy_is_a_writable_copy():
    m = OrientationAngleMatrix(_upper(4))

    a = m.to_numpy()
    a[0, 1] = 9.0

    assert a.flags.writeable
    np.testing.assert_array_equal(m.values, _upper(4))


@pytest.mark.parametrize("n", [1, 2, 5], ids=lambda n: f"dim={n}")
def test_orientation_angle_matrix_n(n):
    assert OrientationAngleMatrix(_upper(n)).n == n


def test_orientation_angle_matrix_asarray_round_trips():
    m = OrientationAngleMatrix(_upper(4))

    np.testing.assert_array_equal(np.asarray(m), _upper(4))
    np.testing.assert_array_equal(
        OrientationAngleMatrix(np.asarray(m)).values, m.values
    )
    np.testing.assert_array_equal(np.degrees(m), np.degrees(_upper(4)))


def test_orientation_angle_matrix_array_follows_copy_semantics():
    m = OrientationAngleMatrix(_upper(3))

    assert np.asarray(m) is m.values
    assert np.array(m, copy=True) is not m.values
    assert np.array(m, copy=True).flags.writeable
    assert np.asarray(m, dtype=np.float32).dtype == np.float32
    with pytest.raises(ValueError, match="copy"):
        np.array(m, dtype=np.float32, copy=False)


def test_orientation_angle_matrix_print_shows_the_array(capsys):
    m = OrientationAngleMatrix(_upper(3))

    print(m)

    assert capsys.readouterr().out == str(_upper(3)) + "\n"


def test_orientation_angle_matrix_repr():
    m = OrientationAngleMatrix(_upper(2))

    assert repr(m) == f"OrientationAngleMatrix({_upper(2)!r})"


# -----------------------------------------------------------------------------
# OrientationAngleMatrix.eigenvector_angles
# -----------------------------------------------------------------------------


@pytest.mark.parametrize("n", [2, 3, 6], ids=lambda n: f"dim={n}")
def test_eigenvector_angles_match_raw_positions(n):
    values = _upper(n)
    m = OrientationAngleMatrix(values)

    for k in range(n - 1):
        angles = m.eigenvector_angles(k)
        assert isinstance(angles, EigenvectorAngles)
        assert angles.azimuth == values[k, k + 1]
        assert isinstance(angles.azimuth, float)
        np.testing.assert_array_equal(angles.inclinations, values[k, k + 2 :])


def test_eigenvector_angles_zero_azimuth_is_read_by_position():
    values = _upper(4)
    values[0, 1] = 0.0
    m = OrientationAngleMatrix(values)

    angles = m.eigenvector_angles(0)

    assert angles.azimuth == 0.0
    np.testing.assert_array_equal(angles.inclinations, values[0, 2:])


def test_eigenvector_angles_row_n_minus_2_has_empty_inclinations():
    m = OrientationAngleMatrix(_upper(4))

    angles = m.eigenvector_angles(2)

    assert angles.azimuth == _upper(4)[2, 3]
    assert angles.inclinations.shape == (0,)


def test_eigenvector_angles_inclinations_are_a_writable_copy():
    m = OrientationAngleMatrix(_upper(4))

    angles = m.eigenvector_angles(0)
    angles.inclinations[0] = 9.0

    assert m.values[0, 2] == _upper(4)[0, 2]


def test_eigenvector_angles_last_eigenvector_raises_value_error():
    m = OrientationAngleMatrix(_upper(4))

    with pytest.raises(ValueError, match="last eigenvector"):
        m.eigenvector_angles(3)


@pytest.mark.parametrize("k", [-1, -4, 4, 10], ids=lambda k: f"k={k}")
def test_eigenvector_angles_out_of_range_raises_index_error(k):
    m = OrientationAngleMatrix(_upper(4))

    with pytest.raises(IndexError, match="out of range"):
        m.eigenvector_angles(k)


def test_eigenvector_angles_is_frozen_and_keyword_only():
    angles = OrientationAngleMatrix(_upper(3)).eigenvector_angles(0)

    with pytest.raises(dataclasses.FrozenInstanceError):
        angles.azimuth = 1.0  # type: ignore[misc]
    with pytest.raises(TypeError):
        EigenvectorAngles(0.0, np.zeros(0))  # type: ignore[misc]


# -----------------------------------------------------------------------------
# orient_eigenvectors: the 1.1.0 API
# -----------------------------------------------------------------------------


def test_orient_eigenvectors_default_method_is_arctan2(eigensystem):
    V, E = eigensystem

    response = orient_eigenvectors(V, E)
    answer = orient_eigenvectors(V, E, method=OrientationMethod.ARCTAN2)

    assert response.method is OrientationMethod.ARCTAN2
    np.testing.assert_array_equal(response.Vor, answer.Vor)
    np.testing.assert_array_equal(
        response.orientation_angles.values, answer.orientation_angles.values
    )


@pytest.mark.parametrize("method", list(OrientationMethod), ids=str)
def test_orient_eigenvectors_string_and_enum_agree(method, eigensystem):
    V, E = eigensystem

    from_enum = orient_eigenvectors(V, E, method=method)
    from_string = orient_eigenvectors(V, E, method=method.value)

    assert from_enum.method is from_string.method is method
    for field in FIELDS:
        np.testing.assert_array_equal(
            np.asarray(getattr(from_enum, field)),
            np.asarray(getattr(from_string, field)),
            err_msg=field,
        )


@pytest.mark.parametrize("flag", [False, True], ids=lambda f: f"orient={f}")
@pytest.mark.parametrize("method", list(OrientationMethod), ids=str)
def test_orient_eigenvectors_records_orient_to_first_orthant(
    method, flag, eigensystem
):
    V, E = eigensystem

    response = orient_eigenvectors(
        V, E, method=method, orient_to_first_orthant=flag
    )

    assert response.orient_to_first_orthant is flag


@pytest.mark.parametrize("flag", [False, True], ids=lambda f: f"orient={f}")
def test_orient_eigenvectors_arctan2_fields_equal_internal_tuple_with_flag(
    flag, eigensystem
):
    V, E = eigensystem

    response = orient_eigenvectors(V, E, orient_to_first_orthant=flag)
    answer = impl.orient_eigenvectors_via_modified_arctan2_method(
        V, E, orient_to_first_orthant=flag
    )

    for field, expected in zip(FIELDS, answer, strict=True):
        np.testing.assert_array_equal(
            np.asarray(getattr(response, field)), expected, err_msg=field
        )


@pytest.mark.parametrize("method", list(OrientationMethod), ids=str)
def test_orient_eigenvectors_orientation_angles_is_the_class(
    method, eigensystem
):
    V, E = eigensystem

    response = orient_eigenvectors(V, E, method=method)

    assert isinstance(response.orientation_angles, OrientationAngleMatrix)
    assert response.orientation_angles.n == V.shape[0]


@pytest.mark.parametrize("method", list(OrientationMethod), ids=str)
def test_generate_oriented_eigenvectors_class_and_array_agree(
    method, eigensystem
):
    V, E = eigensystem
    response = orient_eigenvectors(V, E, method=method)

    R_class = generate_oriented_eigenvectors(response.orientation_angles)
    R_array = generate_oriented_eigenvectors(
        response.orientation_angles.to_numpy()
    )

    np.testing.assert_array_equal(R_class, R_array)
    np.testing.assert_allclose(R_class, response.Vor, atol=1e-12)


def test_generate_oriented_eigenvectors_kth_accepts_the_class(eigensystem):
    V, E = eigensystem
    angles = orient_eigenvectors(V, E).orientation_angles

    for k in range(1, angles.n + 1):
        np.testing.assert_array_equal(
            generate_oriented_eigenvectors(angles, kth_eigenvector=k),
            generate_oriented_eigenvectors(angles.to_numpy(), k),
            err_msg=f"k {k}",
        )


def test_eigen_exports():
    import thucyd.eigen

    assert thucyd.eigen.__all__ == [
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
    for name in thucyd.eigen.__all__:
        assert hasattr(thucyd.eigen, name), name
