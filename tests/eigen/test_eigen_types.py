"""
-------------------------------------------------------------------------------

Unit tests for the .types module of thucyd.eigen, and for the
OrientedEigensystem that orient_eigenvectors returns.

-------------------------------------------------------------------------------
"""

import dataclasses

import numpy as np
import pytest

from thucyd.eigen import OrientedEigensystem, impl, orient_eigenvectors

FIELDS = ("V", "E", "sign_flips", "angles_matrix", "sort_indices")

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
            getattr(response, field), expected, err_msg=field
        )


@pytest.mark.parametrize("method", ["arcsin", "arctan2"])
def test_orient_eigenvectors_records_method(method, eigensystem):
    V, E = eigensystem

    response = orient_eigenvectors(V, E, method=method)

    assert response.method == method


def test_orient_eigenvectors_records_default_method(eigensystem):
    V, E = eigensystem

    assert orient_eigenvectors(V, E).method == "arcsin"


@pytest.mark.parametrize("field", [*FIELDS, "method"])
def test_oriented_eigensystem_is_frozen(field, result):
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(result, field, None)


def test_oriented_eigensystem_is_keyword_only(result):
    values = [getattr(result, field) for field in (*FIELDS, "method")]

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

    assert names == (*FIELDS, "method")


def test_oriented_eigensystem_is_exported():
    import thucyd.eigen

    assert "OrientedEigensystem" in thucyd.eigen.__all__
    assert thucyd.eigen.OrientedEigensystem is OrientedEigensystem
