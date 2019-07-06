"""
-------------------------------------------------------------------------------

Unit tests for the .impl module of thucyd.eigen.

-------------------------------------------------------------------------------
"""

import unittest
import numpy as np

from src.thucyd.eigen import impl


# noinspection SpellCheckingInspection,PyPep8Naming
class TestEigenImpl(unittest.TestCase):
    """
    Unit tests for the eigen.basis module.
    """

    def test_sort_eigenvectors_descending_for_dimensions_2_thru_10(self):
        """
        Confirm that utils.sort_eigenvectors(V, E) correctly sorts V given a
        random order of signed eigenvalues E.
        """

        # setup dimensions
        num_dims = 9  # skip 0 dim
        dims = 2 + np.arange(num_dims)

        # set seed
        np.random.seed(1)

        # iter through dimensions
        for dim in dims:

            # setup V, E
            #   V = [[0, 1, 2, 3, ...
            #        [0, 1, 2, 3, ...
            cols = np.arange(dim)
            V = np.repeat(cols[np.newaxis, :], dim, axis=0)

            # E with random (albeit reproducible) signed values
            e_values = np.random.uniform(-10, 10, dim)
            E = np.diag(e_values)

            # call
            Vsort, Esort, sort_indices = impl.sort_eigenvectors(V, E)

            # validate sort is descending on abs(diag(E))
            e_abs = np.fabs(np.diag(Esort))
            self.assertTrue(
                all(e_abs[i] >= e_abs[i + 1] for i in range(len(e_abs) - 1))
            )

            # validate sort vector is as expected
            e_values = np.diag(E)
            answer = np.argsort(np.fabs(e_values))[::-1]
            self.assertSequenceEqual(list(sort_indices), list(answer))

            # setup tests
            precision = 6
            rebase = np.power(10, precision)

            # validate Esort is sorted
            answer = e_values[sort_indices]
            self.assertSequenceEqual(
                np.round(rebase * np.diag(Esort)).tolist(),
                np.round(rebase * answer).tolist())

            # validate Vsort is sorted
            self.assertSequenceEqual(Vsort[0, :].tolist(),
                                     list(sort_indices))

    def test_make_givens_rotation_matrix_in_subspace_across_cursors(self):
        """
        Validates that a proper Givens matrix is constructed by testing
        that the determinant of the four Givens points is one, as expected for
        a rotation matrix.
        """

        # setup dimensions
        full_dim = 10

        # setup cursor array
        cursors = np.arange(full_dim)

        # iterate on cursors
        for cursor in cursors:

            # setup sub-cursors array
            sub_cursors = np.arange(cursor + 1, full_dim)

            # iterate on sub-cursors
            for sub_cursor in sub_cursors:

                # run-test: make a Givens matrix
                R = impl.make_givens_rotation_matrix_in_subspace(
                    full_dim, cursor, sub_cursor, np.pi / 6.)

                a = R[cursor, cursor]
                b = R[cursor, sub_cursor]
                c = R[sub_cursor, cursor]
                d = R[sub_cursor, sub_cursor]
                det = a * d - b * c

                # test
                self.assertAlmostEqual(det, 1.0)

    def test_construct_subspace_rotation_matrix_matches_sweep_expectation(self):
        """
        Tests the basis.construct_subspace_rotation_matrix function for the
        case where Givens rotation angles sweep from (-90: 90) deg uniformly
        based on the size of the current sub-dimension.

        Notes
        -----

        Tests the focus function by building up a rotation matrix R from
        locally-held angles and then testing that the matrix is built by the
        focus fcxn.

        Since the calculation of R is essentially mechanical, this test simply
        confirms that the called function operates as expected.

        The rotation angles follow the pattern

            sub-dim 1: [0]
            sub-dim 2: [-45, 45]
            sub-dim 3: [-60, 0, 60]
            ...
        """

        # setup dimensions
        full_dims = np.arange(2, 11)

        # test setup
        precision = 6
        rebase = np.power(10, precision)

        # test-setup: iterate on full dimensions
        for full_dim in full_dims:

            # setup cursor array
            cursors = np.arange(full_dim)

            # test-setup: iterate on cursors
            for cursor in cursors:

                # setup sub-cursors array
                sub_cursors = np.arange(cursor + 1, full_dim)

                # setup test angles as vector in full-dim
                angles_test = np.zeros(full_dim)
                num_angles = angles_test[cursor + 1:].shape[0]

                # uniformly distribute angles on (-90, 90) centered at zero
                def angles_gen(n):
                    if n > 0:
                        return \
                            np.array([x for x in (np.pi / n) * np.arange(n)]) \
                            - np.pi / 2. * (n - 1) / n
                    else:
                        return np.array([])

                angles_test[cursor + 1:] = angles_gen(num_angles)

                R_test = np.eye(full_dim)

                # test-setup: calculate R explicitly
                for sub_cursor in sub_cursors[::-1]:

                    # noinspection PyUnresolvedReferences
                    R_test = impl.make_givens_rotation_matrix_in_subspace(
                        full_dim, cursor, sub_cursor,
                        angles_test[sub_cursor]
                    ).dot(R_test)

                # run-test: make call to focus function
                R_response = \
                    impl.construct_subspace_rotation_matrix(
                        full_dim, cursor, angles_test
                    )

                # test element wise
                with self.subTest(
                        msg="test element wise - fdim {0} sdim {1}"
                                .format(full_dim, full_dim - cursor + 1)):

                    self.assertSequenceEqual(
                        np.round(rebase * R_response).tolist(),
                        np.round(rebase * R_test).tolist())

                # test against identity
                I_from_RR = R_response.T.dot(R_test)

                with self.subTest(
                        msg="test R'R == identity - fdim {0} sdim {1}"
                                .format(full_dim, full_dim - cursor + 1)):

                    self.assertSequenceEqual(
                        np.round(rebase * I_from_RR).tolist(),
                        np.round(rebase * np.eye(full_dim)).tolist())

    def test_solve_rotation_angles_in_subdimension_for_const_vcol(self):
        """
        Tests the basis.solve_rotation_angles_in_subdimension function in the
        case where the elements of `Vcol` are the same and set to
        1 / sqrt(full-dim).

        Notes
        -----
        The calculation of angles and the organization of (full-dim, cursor)
        tuples are different concerns. Here, the embedded angles from a single
        full dimension are calculated theoretically and via test, and the two
        angle vectors are compared element by element for a near match.
        """

        # setup
        full_dim = 20
        cursor = 0

        # work through theoretic answer
        v = 1. / np.sqrt(full_dim)
        sub_cursors = np.arange(cursor + 1, full_dim)
        angles_work = np.zeros(full_dim + 1)
        r = 1.

        for sub_cursor in sub_cursors[::-1]:

            r *= np.cos(angles_work[sub_cursor + 1])
            angles_work[sub_cursor] = np.arcsin(v / r)

        angles_answer = angles_work[:full_dim]

        # setup for test call
        Vcol = np.ones(full_dim)
        Vcol /= np.linalg.norm(Vcol)

        # run-test: call focus fcxn
        angles_response = \
            impl.solve_rotation_angles_in_subdimension(full_dim, cursor, Vcol)

        # test setup
        precision = 6
        rebase = np.power(10, precision)

        # test element wise
        self.assertSequenceEqual(
            np.round(rebase * angles_response).tolist(),
            np.round(rebase * angles_answer).tolist())

    def test_reduce_dimension_by_one_at_full_dimension(self):
        """
        Test `reduce_dimension_by_one` to ensure that the subspace dimension is
        indeed reduced by one. This test treats only the subspace = full space
        case.
               -            -     -            -
               | *  *  *  * |     | 1          |
        R.T x  | *  *  *  * |  =  |    *  *  * |
               | *  *  *  * |     |    *  *  * |
               | *  *  *  * |     |    *  *  * |
               -            -     -            -

        The 1 on the upper-left pivot is tested for.
        """

        # setup dimensions
        full_dims = np.arange(2, 11)

        # test-setup: iterator on full dimensions
        for full_dim in full_dims:

            # we'll only treat the case of full sub-space
            cursor = 0

            # setup a mock eigenvector
            A = np.eye(full_dim)
            A[:, 0] = 1. / np.sqrt(full_dim)
            V, _ = np.linalg.qr(A)

            # flip the sign if necy
            sign_flip = 1.0 if V[cursor, cursor] >= 0.0 else -1.0
            V[:, cursor] *= sign_flip

            # call focus fcxn
            V, _ = impl.reduce_dimension_by_one(full_dim, cursor, V)

            # test the first pivot
            self.assertAlmostEqual(V[cursor, cursor], 1.)

    def test_reduce_dimension_by_one_across_all_dimensions(self):
        """
        Test `reduce_dimension_by_one` from full dimension down to null sub-
        space dimension to verify that the upper-left pivot of the current
        subspace is transformed to a 1 value.

        This test is an extension of the simpler
        `test_reduce_dimension_by_one_at_full_dimension` test.

               -            -     -            -
               | *  *  *  * |     | 1          |
        R.T x  | *  *  *  * |  =  |    *  *  * | ,
               | *  *  *  * |     |    *  *  * |
               | *  *  *  * |     |    *  *  * |
               -            -     -            -

               -            -     -            -
               | 1          |     | 1          |
        R'.T   |    *  *  * |  =  |    1       |
               |    *  *  * |     |       *  * |
               |    *  *  * |     |       *  * |
               -            -     -            -

        and so on.
        """

        # setup dimensions
        full_dims = np.arange(2, 11)

        # test-setup: iterator on full dimensions
        for full_dim in full_dims:

            # setup a mock eigenvector
            A = np.eye(full_dim)
            A[:, 0] = 1. / np.sqrt(full_dim)
            V, _ = np.linalg.qr(A)

            # setup cursor array
            cursors = np.arange(full_dim)

            # test-setup: iterate on cursors
            for cursor in cursors:

                # flip the sign if necy
                sign_flip = 1.0 if V[cursor, cursor] >= 0.0 else -1.0
                V[:, cursor] *= sign_flip

                # call focus fcxn
                V, _ = impl.reduce_dimension_by_one(full_dim, cursor, V)

                # test the first pivot
                self.assertAlmostEqual(V[cursor, cursor], 1.)

    def test_orient_eigenvectors_for_expected_sign_flips_over_dimensions(
            self):
        """
        Test `orient_eigenvectors` for expected sign flips given a mock
        eigenvector matrix.

        This test is end-to-end in that an test eigenvector matrix is passed
        into the focus function and the resultant sign-flip vector is tested.
        This test is not so strong because the expected sign-flip vector
        has no theoretical importance but is only the result of previous
        observation. In this sense, this unit test is more like a regression
        test.
        """

        # setup dimensions
        full_dims = np.arange(2, 11)

        # test-setup: iterator on full dimensions
        for full_dim in full_dims:

            # setup a mock eigenvector and eigenvalue mtx
            A = np.eye(full_dim)
            A[:, 0] = 1. / np.sqrt(full_dim)
            V, _ = np.linalg.qr(A)
            E = np.diag(np.arange(full_dim)[::-1])

            # run-test: call focus fcxn
            Vor, Eor, sign_flip_response, theta_matrix, sort_indices = \
                impl.orient_eigenvectors(V, E)

            # make expected flip vector (answer found from cmdline run,
            # therefore this is more of a regression test than a unit test)
            sign_flip_answer = -1. * np.ones(full_dim)
            sign_flip_answer[-1] = 1.

            self.assertSequenceEqual(list(sign_flip_response),
                                     list(sign_flip_answer))

    def test_orient_eigenvectors_when_sign_flips_are_forced(self):
        """
        Similar to test_orient_eigenvectors_for_expected_sign_flips-
        _over_dimensions above but here column signs at the input are flipped
        by hand. The expectation is that the `orient_eigenvectors` call
        discovers these flips and reports them accordingly.
        """

        # setup dimensions
        full_dims = np.arange(2, 11)

        # test-setup: iterator on full dimensions
        for full_dim in full_dims:

            # setup a mock eigenvector and eigenvalue mtx
            A = np.eye(full_dim)
            A[:, 0] = 1. / np.sqrt(full_dim)
            V, _ = np.linalg.qr(A)
            E = np.diag(np.arange(full_dim)[::-1])

            # make expected flip vector (answer found from cmdline run,
            # therefore this is more of a regression test than a unit test)
            sign_flip_answer = -1. * np.ones(full_dim)
            sign_flip_answer[-1] = 1.

            # setup cursor array
            cursors = np.arange(full_dim - 1)

            # test-setup: iterate on cursors
            for cursor in cursors[::-1]:

                # force a flip on the cursor column
                V[:, cursor] *= -1.

                # update the expected answer
                sign_flip_answer[cursor] *= -1.

                # run-test: call focus fcxn
                _, _, sign_flip_response, _, _ = \
                    impl.orient_eigenvectors(V, E)

                self.assertSequenceEqual(list(sign_flip_response),
                                         list(sign_flip_answer))

    def test_generate_oriented_eigenvectors_over_dimensions(self):
        """
        Compares two oriented eigenvector bases:

        (1)    Vor = V S

        and

        (2)    Vor = R .

        Representation (1) comes from the return of `orient_eigenvectors`,
        tested above, and (2) comes from `generate_oriented_eigenvectors`,
        the focus function for this test.
        """

        # setup dimensions
        full_dims = np.arange(2, 11)

        # test setup
        precision = 6
        rebase = np.power(10, precision)

        # test-setup: iterator on full dimensions
        for full_dim in full_dims:

            # setup a mock eigenvector and eigenvalue mtx
            A = np.eye(full_dim)
            A[:, 0] = 1. / np.sqrt(full_dim)
            V, _ = np.linalg.qr(A)
            E = np.diag(np.arange(full_dim)[::-1])

            # test-setup: cast into an oriented basis
            Vor_answer, _, _, theta_matrix, sort_indices = \
                impl.orient_eigenvectors(V, E)

            # run-test: call focus fcxn
            Vor_response = impl.generate_oriented_eigenvectors(theta_matrix)

            # test element wise
            with self.subTest(
                    msg="test dimension: {0}".format(full_dim)):

                self.assertSequenceEqual(
                    np.round(rebase * Vor_response).tolist(),
                    np.round(rebase * Vor_answer).tolist())

    def test_generate_oriented_eigenvectors_kth_over_dimensions(self):
        """
        A separate test confirmed that Vor = V S = R. To generate R, a
        cascade of rotation matrices was built.

        When called with a particular index (kth index),

            generate_oriented_eigenvectors(angles_matrix, k)

        returns the rotation matrix R_k associated with the kth eigenvector.
        In order to validate the correctness the relation

            Vor[:, :(k+1)] ~ R_1 R_2 ... R_k

        is tested. Defining W_k = R_1 R_2 ... R_k, the test reduces to

            -         -       -          -
            | . . + + |       | . .  * * |
            | . . + + |   ~   | . .  * * |
            | . . + + |       | . .  * * |
            | . . + + |       | . .  * * |
            -         -       -          -
               Vor                W_k

        where the norm of the . columns ought to be ~zero whereas the norm of
        the (+, *) columns ought to be > 0.

        """

        # setup dimensions
        full_dims = np.arange(2, 11)

        # test-setup: iterator on full dimensions
        for full_dim in full_dims:

            # setup a mock eigenvector and eigenvalue mtx
            A = np.eye(full_dim)
            A[:, 0] = 1. / np.sqrt(full_dim)
            V, _ = np.linalg.qr(A)
            E = np.diag(np.arange(full_dim)[::-1])

            # test-setup: cast into an oriented basis
            Vor, _, _, theta_matrix, sort_indices = \
                impl.orient_eigenvectors(V, E)

            # test setup
            precision = 6
            rebase = np.power(10, precision)
            np.set_printoptions(precision=precision, suppress=True)

            def fix(v):
                return np.round(rebase * v)

            # build W_k
            W_k = np.eye(full_dim)

            # test-setup: iterate across columns in (Vor, W_k)
            for cursor in np.arange(full_dim):

                k = cursor + 1

                # run-test: call focus fcxn
                W_k = W_k.dot(
                    impl.generate_oriented_eigenvectors(theta_matrix, k)
                )

                # compute norms across select matrix entries
                first_k_columns_norm = np.linalg.norm(
                    Vor[:, :k] - W_k[:, :k]
                )

                remaining_columns_norm = np.linalg.norm(
                    Vor[:, k:] - W_k[:, k:]
                )

                # test norms
                with self.subTest(
                        msg="test k-columns match - fdim {0} k {1}"
                                .format(full_dim, k)):

                    # the first k columns match
                    self.assertEqual(0., fix(first_k_columns_norm))

                    # the remaining columns mismatch in general
                    # however, when there is only one rotation left, that
                    # rotation is the identity
                    #       R_(full_dim) = I
                    # so the last column of W_k will match Vor one step before
                    # k = full_dim.
                    if k < full_dim - 1:
                        self.assertNotEqual(0., fix(remaining_columns_norm))
                    else:
                        self.assertEqual(0., fix(remaining_columns_norm))



