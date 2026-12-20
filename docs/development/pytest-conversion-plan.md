# thucyd: convert the tests from unittest to native pytest

GitLab issue **#11** · branch `feature/issue-11.01`

The tests are rewritten in native pytest style. The library code in `src/` is not changed. pytest already collects the existing `unittest.TestCase` class; this work removes `unittest` entirely.

---

## 1. Current state

- **One file, one class:** `tests/eigen/test_eigen_impl.py` (~1100 lines) has one class, `TestEigenImpl(unittest.TestCase)`, with 21 test methods.
- **`setUp`** sets four constants: `_full_dim_min = 2`, `_full_dim_max = 21`, `_precision = 6` and `_rebase = 10**6`.
- **Assertions:** `assertSequenceEqual` (17), `assertAlmostEqual` (8), `assertEqual` (4), `assertRaises` (3), `assertWarns` (2), `assertTrue` (2), `assertFalse` (1), `assertNotEqual` (1), and `self.fail` (3).
- **`subTest`:** 23 uses, mostly inside loops over dimension, with messages such as `f"dim: {full_dim}"`.
- **Roundabout "must not" idioms:**
  - `test_orient_eigenvectors_executes_with_known_methods` checks that no exception is raised by wrapping `assertRaises(Exception)` in `try` / `except AssertionError` / `else: self.fail(...)`.
  - `test_orient_eigenvectors_warns_on_eval_matrix_interface` does the same with `assertWarns(FutureWarning)` to check that no warning is raised.
- **A vacuous assertion:** `test_sort_eigenvectors_are_descending_for_nonequal_eigenvalues` asserts `np.all(np.array(e_abs[i] >= e_abs[i + 1] for i in range(dim)))`.
  - `np.array` wraps the generator object without evaluating it, so the assertion is always true.
  - If it were evaluated, `range(dim)` would index past the end at `i = dim - 1`.
- **Randomness:** several tests call `np.random.seed(...)` once and then draw inputs inside a loop over dimensions. The draws for one dimension therefore depend on the draws for the dimensions before it.
- **Coverage oddity:** one test loops over `dims[:1]`, so it checks only dimension 2.
- **Typo:** a test is named `test_hangle_eigenvalue_input_cases`.
- **Leftovers from `unittest discover`:** `tests/__init__.py` and `tests/eigen/__init__.py`.
- **Ruff per-file ignores for `tests/**`:**
  - `E501`, for long `subTest` messages;
  - `NPY002`, for the legacy `np.random` calls;
  - `B017`, for `assertRaises(Exception)`.

## 2. Workflow

1. **Git:**
   1. Branch `feature/issue-11.01`, cut from `master`.
   2. Changes reach `master` only through an MR.
   3. Commit messages start with `issue #11: ` and end with the `Co-Authored-By` trailer.
2. **Cloud session:**
   1. Commits go through the GitLab connector (`add_commit`).
   2. After each commit, the local checkout is reset to `origin/feature/issue-11.01`.
   3. The connector's tools are deferred, so they are loaded with ToolSearch.
3. **Progress:** ticked in the §8 checklist by committing this file.
4. **Merging:** once the MR pipeline is green, Claude merges with a merge commit (not squash) and deletes the source branch.

## 3. Conversion rules

1. **Structure:**
   1. The class becomes module-level `test_*` functions.
   2. `setUp` becomes module constants: `FULL_DIM_MIN`, `FULL_DIM_MAX`, `PRECISION`, `REBASE`.
   3. `import unittest` is removed, and `import pytest` is added.
2. **Assertions keep their exact meaning:**
   1. `assertEqual(a, b)` / `assertNotEqual` / `assertTrue(x)` / `assertFalse(x)` become `assert a == b` / `assert a != b` / `assert x` / `assert not x`.
   2. `assertSequenceEqual` on the rounded, rebased values becomes `np.testing.assert_array_equal` on the same rounded values. The rounding stays; only the failure message improves.
   3. `assertAlmostEqual(a, b)` (7 places by default) becomes `assert a == pytest.approx(b, abs=1e-7)`. Where `places=` is given, use `abs=10**-places`.
3. **Exceptions and warnings:**
   1. `assertRaises(E)` becomes `pytest.raises(E)`, and `assertWarns(W)` becomes `pytest.warns(W)`.
   2. "Must not raise": call the function directly, since any exception fails the test.
   3. "Must not warn": wrap the call in `warnings.catch_warnings()` with `warnings.simplefilter("error", FutureWarning)`.
4. **`subTest` loops become `@pytest.mark.parametrize`** over the loop variable, with readable ids such as `dim=5`.
   1. Where the old loop ran over `range(self._full_dim_min, self._full_dim_max)`, parametrize over `range(FULL_DIM_MIN, FULL_DIM_MAX)`. Don't widen or narrow the range. `dims[:1]` stays `[2]`, and gets a comment explaining why.
   2. Several `subTest` blocks inside one loop iteration (e.g. "angles" and "vector") become plain asserts in the same parametrized case.
   3. Non-dimension subtests (e.g. the "arcsin" and "arctan2" methods) become parametrize cases too.
5. **Randomness:**
   1. Every test stays deterministic.
   2. Where parametrizing breaks one shared random stream into separate cases, seed inside each case with the legacy API: `np.random.seed(SEED + dim)`, with the test's original seed as `SEED`. The `NPY002` ignore stays.
   3. Don't switch to `np.random.default_rng`: that changes the test data and is a separate decision.
   4. If a test fails only because its random inputs changed, record it under Notes, then investigate it. Don't loosen the check.
6. **Fixes:**
   1. The vacuous sort assertion becomes `assert np.all(e_abs[:-1] >= e_abs[1:])`.
   2. `test_hangle_...` is renamed `test_handle_...`.
7. **Fixtures:** use a pytest fixture only where several tests build the same input. Constants stay constants. Add no `conftest.py` unless it is needed.
8. **Comments and docstrings:** keep the existing test docstrings, and the comments that explain the math.

## 4. Lint

1. Add `"PT"` (flake8-pytest-style) to `[tool.ruff.lint] select`, with the comment `# pytest style`.
2. Remove `B017` from the `tests/**` per-file ignores, since the `assertRaises(Exception)` idiom is gone.
3. Remove `E501` from them too if nothing needs it any more. Otherwise keep it, and say why in the comment.
4. Keep `NPY002`.
5. Update the comment above the ignores to match.

## 5. Baseline and equivalence

1. **Baseline, before any change, on `master`:**
   1. `uv run --locked pytest --cov=thucyd --cov-branch --cov-report=term`;
   2. record the number of tests and the line and branch coverage of `src/thucyd/eigen/impl.py` under Notes.
2. **After the conversion:**
   1. all tests pass;
   2. coverage is at least the baseline;
   3. every old test method maps to a new test function, with the same name except for the typo fix.
3. **Mapping table:** put old method → new function (and its number of parametrized cases) under Notes.
4. **Sensitivity check:** for the fixed sort assertion, temporarily reverse the sort order locally and confirm the test now fails. Don't commit that change.

## 6. Commit sequence

1. `issue #11: pytest conversion plan; CLAUDE.md points at it`
2. `issue #11: record baseline test count and coverage`
3. `issue #11: tests become module functions; setUp becomes constants; plain asserts`
4. `issue #11: subTest loops become parametrized cases`
5. `issue #11: pytest.raises / pytest.warns; must-not-raise and must-not-warn idioms`
6. `issue #11: fix vacuous sort assertion; fix test-name typo`
7. `issue #11: remove tests/__init__.py files`
8. `issue #11: ruff PT rules; drop unittest-only per-file ignores`
9. `issue #11: CHANGELOG Unreleased; CLAUDE.md test conventions`

Commits 3–5 may be merged into fewer commits if splitting them leaves the file broken in between. Every commit must pass the tests.

## 7. Verification

1. `uv run --locked pytest` passes on 3.12.
2. Coverage is at least the baseline (§5).
3. `uv run --locked ruff check` and `ruff format --check` are clean, with `PT` enabled.
4. `grep -rn unittest tests/` finds nothing.
5. `uv lock --check` passes.
6. The branch pipeline is green, then the MR pipeline is green.

## 8. Progress checklist

To resume:
1. Read this file from `feature/issue-11.01`.
2. Check the branch's commits and its latest pipeline.
3. Continue from the first unticked item.

### A. Prerequisites
- [x] Issue #11 opened
- [x] 1. Plan on the branch; CLAUDE.md points at it
- [x] Author says go

### B. Setup
- [x] Repo cloned; `uv sync --locked` works
- [x] 2. Baseline recorded under Notes

### C. Commits (§6)
- [x] 3. module functions, constants, plain asserts
- [x] 4. parametrize
- [x] 5. raises / warns idioms (combined with 3)
- [x] 6. vacuous assertion and typo fixes
- [x] 7. remove tests/__init__.py files
- [x] 8. ruff PT rules and ignores
- [ ] 9. CHANGELOG and CLAUDE.md

### D. Verification (§7)
- [ ] 1. pytest passes on 3.12
- [ ] 2. coverage at least the baseline; mapping table under Notes
- [ ] 3. ruff clean with PT
- [ ] 4. no `unittest` left in tests/
- [ ] 5. sensitivity check of the fixed sort assertion done

### E. GitLab
- [ ] Branch pipeline green
- [ ] MR opened into `master` with `Closes #11`
- [ ] MR pipeline green
- [ ] Merged with a merge commit; source branch deleted; #11 closed

### F. Hand-off
- [ ] Final report to the author, including deviations from this plan

### Notes
<!-- baseline, mapping table, seed changes, deviations, pipeline URLs, commit SHAs -->

**Baseline** (master `da5d833`, Python 3.12.3, `uv run --locked pytest --cov=thucyd --cov-branch --cov-report=term`):

- 21 tests, all passing.
- `src/thucyd/eigen/impl.py`: 123 statements, 0 missed; 40 branches, 0 partial. Line 100 %, branch 100 %.
- TOTAL: 129 statements, 40 branches, 100 %.
