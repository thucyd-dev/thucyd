# thucyd 1.1.0: correct the 1.0.0 public API; yank 1.0.0

GitLab issue **#15** · branch `feature/issue-15.01`

**Goal:** the public API uses the author's names and types. The results are `Vor` and `Eor` (`or` = oriented), plus a method enum defaulting to `arctan2`, a class for the orientation angles, vector-only eigenvalues, and a result that records how it was produced. This is released as **1.1.0**. 1.0.0 is yanked (§8), so 1.1.0 is the first 1.x API that people build on. The internal algorithms are not changed.

---

## 1. Current state (1.0.0)

1. **`orient_eigenvectors(V, E, method="arcsin", orient_to_first_orthant=False)`** returns `OrientedEigensystem` (`src/thucyd/eigen/types.py`):
   1. it is frozen, keyword-only, slotted, with `eq=False`;
   2. its fields are `V`, `E`, `sign_flips`, `angles_matrix`, `sort_indices` and `method` (a string);
   3. it does not record `orient_to_first_orthant`.
2. **`method`** is a string `Literal["arcsin", "arctan2"]`, defaulting to `"arcsin"`. An unknown method raises `RuntimeError`.
3. **`E`** may be a vector or a matrix. For a matrix, `handle_eigenvalue_input` takes the diagonal and a `FutureWarning` is raised. `Eor` is always a vector of shape `(n,)`.
4. **`generate_oriented_eigenvectors(angles_matrix, kth_eigenvector=None)`** returns the rotation `R`.
5. **The angle matrix** is a plain array. In the internal 5-tuple it is `theta_matrix`.
6. **`pyproject.toml`** has a per-file ignore, `"src/thucyd/eigen/impl.py" = ["B028"]`, which exists only for that `FutureWarning`.
7. **Internals** (`orient_eigenvectors_via_*`, the angle solvers, `sort_eigenvectors`) return tuples and stay as they are. `solve_rotation_angles_in_subdimension_via_arcsin` **must stay**.

## 2. Workflow and autonomy

1. **Git:**
   1. Branch `feature/issue-15.01`, cut from `master`.
   2. Changes reach `master` only through an MR.
   3. Commit messages start with `issue #15: ` and end with the `Co-Authored-By` trailer.
   4. Merge when the MR pipeline is green; the source branch is deleted.
   5. `feature/issue-15.02` is for the post-release recipe `sha256` update.
2. **Cloud session:**
   1. Commits go through the GitLab connector (`add_commit`), whose tools are loaded with ToolSearch.
   2. After each commit, reset the local checkout to the branch on `origin`.
3. **Do not prompt the author.**
   1. Decide everything yourself and record decisions under Notes.
   2. Ask only when a step is truly impossible for you.
4. **Progress:** tick the §12 checklist by committing this file.

## 3. Types (`src/thucyd/eigen/types.py`)

### 3a. Named array types (for IDE hover)

```python
EigenvectorMatrix: TypeAlias = NDArray[np.floating]   # (n, n), columns are eigenvectors
EigenvalueVector: TypeAlias = NDArray[Any]            # (n,)
RotationMatrix: TypeAlias = NDArray[np.floating]      # (n, n) rotation R
```

Use these in every public signature and field where they apply.

### 3b. `OrientationMethod`

```python
class OrientationMethod(StrEnum):
    ARCSIN = "arcsin"     # principally for temporally sequential regressions
    ARCTAN2 = "arctan2"   # for temporally sequential covariance analysis
```

1. **Strings still work:** a `StrEnum` member equals its string, so `method="arcsin"` keeps working. Coerce input with `OrientationMethod(method)`.
2. **An unknown method raises `ValueError`**, with a message listing the valid members. It was `RuntimeError`; record the change in the CHANGELOG.
3. **The enum's docstring** carries the author's wording for each member, exactly as above.

### 3c. `EigenvectorAngles`

```python
@dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class EigenvectorAngles:
    azimuth: float                       # M[k, k+1]: the major angle
    inclinations: NDArray[np.floating]   # M[k, k+2:]: the minor angles (may be empty)
```

### 3d. `OrientationAngleMatrix`

```python
@dataclass(frozen=True, slots=True, eq=False)
class OrientationAngleMatrix:
    values: NDArray[np.floating]   # (n, n), strictly upper triangular, read-only
```

1. **`__post_init__`:**
   1. check that `values` is 2-D and square, and zero on and below the diagonal (`np.all(np.tril(values) == 0)`, an exact test, since the solvers write exact zeros); otherwise raise `ValueError`;
   2. store a copy with `flags.writeable = False`, so the invariant can't be broken in place. A frozen dataclass sets attributes with `object.__setattr__`.
2. **`n`** (property): the dimension.
3. **`eigenvector_angles(k: int) -> EigenvectorAngles`:**
   1. **The azimuth is found by position, not by "first nonzero":** `azimuth = float(values[k, k + 1])`, `inclinations = values[k, k + 2:].copy()`. An angle can legitimately be exactly 0, e.g. for a sparse eigenvector.
   2. `k` must satisfy `0 <= k <= n - 2`.
   3. `k == n - 1` raises `ValueError`, saying that the last eigenvector carries no angles.
   4. Any other out-of-range `k` raises `IndexError`.
   5. No negative indexing.
4. **`to_numpy()`:** returns a writable copy of `values`.
5. **`__array__(self, dtype=None, copy=None)`:** so `np.asarray(m)`, `np.degrees(m)` and other NumPy functions work. Follow NumPy 2's `copy` semantics.
6. **`__str__`:** delegates to `str(self.values)`, so `print(m)` shows the matrix.
7. **`__repr__`:** `OrientationAngleMatrix(` + the array's repr + `)`.
8. **Docstring:**
   1. explain the layout: row `k` holds eigenvector `k`'s Givens angles, with the azimuth (major angle) at `[k, k+1]` and the inclinations (minor angles) after it;
   2. explain that for `ARCTAN2` the azimuth spans [-pi, pi] and the inclinations [-pi/2, pi/2], and for `ARCSIN` all angles span [-pi/2, pi/2];
   3. include doctests for `eigenvector_angles`, `to_numpy` and `print`.

### 3e. `OrientedEigensystem` (redefined)

```python
@dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class OrientedEigensystem:
    Vor: EigenvectorMatrix                    # oriented eigenvector matrix
    Eor: EigenvalueVector                     # eigenvalues aligned with Vor's columns, shape (n,)
    sign_flip_vector: NDArray[Any]            # +/-1 applied to the sorted V's columns
    orientation_angles: OrientationAngleMatrix
    sort_indices: NDArray[np.intp]            # Vsort = V[:, sort_indices]
    method: OrientationMethod                 # method used
    orient_to_first_orthant: bool             # flag as passed
```

The `or` suffix marks the *oriented* results as distinct from the inputs `V` and `E`; that is why those names are kept.

## 4. API (`src/thucyd/eigen/impl.py`)

1. **The new signature:**
   ```python
   def orient_eigenvectors(
       V: EigenvectorMatrix,
       E: EigenvalueVector,
       method: OrientationMethod | str = OrientationMethod.ARCTAN2,
       orient_to_first_orthant: bool = False,
   ) -> OrientedEigensystem:
   ```
2. **Validation at the boundary**, each failure raising a `ValueError` that says exactly what's wrong:
   1. `V` must be 2-D and square;
   2. `E` must be **1-D** with `len(E) == V.shape[0]`. A 2-D `E` gets a message saying that `E` must be a vector of eigenvalues.
3. **Remove matrix-`E` support:**
   1. delete `handle_eigenvalue_input` and its `FutureWarning`;
   2. remove the `B028` per-file ignore for `impl.py`, and its comment, from `pyproject.toml`;
   3. remove any tests for the deleted function and the warning.
4. **Build the result:**
   1. call the internal method function as now;
   2. wrap `theta_matrix` in `OrientationAngleMatrix`;
   3. record `method` (as the enum) and `orient_to_first_orthant` (as passed).

   `orient_to_first_orthant` only affects `ARCTAN2`. The docstring says so, and the flag is still recorded as passed.
5. **`generate_oriented_eigenvectors`:**
   1. rename the parameter `angles_matrix` to `orientation_angles`;
   2. accept `OrientationAngleMatrix | NDArray[np.floating]`, converting with `np.asarray`;
   3. return `RotationMatrix`.

   The natural call is `generate_oriented_eigenvectors(result.orientation_angles)`.
6. **Exports:** `thucyd.eigen.__all__` lists `orient_eigenvectors`, `generate_oriented_eigenvectors`, `OrientedEigensystem`, `OrientationAngleMatrix`, `EigenvectorAngles`, `OrientationMethod`, `EigenvectorMatrix`, `EigenvalueVector` and `RotationMatrix`. The top-level `thucyd` docstring names the main entry points.
7. **Method wording** in every docstring and the README, exactly as the author gave it:
   - **`arcsin`** is principally for **temporally sequential regressions**;
   - **`arctan2`** is for **temporally sequential covariance analysis**.

   Present them as equally valid, and say that `ARCTAN2` is the default.

## 5. Tests

1. Update the existing API tests to the new field names and the enum.
2. **The default:** `orient_eigenvectors(V, E)` uses `ARCTAN2`, and `result.method is OrientationMethod.ARCTAN2`.
3. **Strings and the enum** produce the same results. An unknown method raises `ValueError`.
4. **Recording:** `orient_to_first_orthant` is recorded as passed, for both methods.
5. **Validation errors:**
   1. a non-square `V`;
   2. a 1-D `V`;
   3. a 2-D `E`;
   4. a length mismatch between `E` and `V`.
6. **`OrientationAngleMatrix`:**
   1. it rejects a non-square or not-strictly-upper-triangular input;
   2. `values` is read-only, while `to_numpy()` is a writable copy;
   3. `np.asarray` round-trips;
   4. `print` shows the array.
7. **`eigenvector_angles`:**
   1. it returns the correct positions for every `k`, compared with the raw matrix;
   2. a row whose azimuth is exactly 0 still reports `azimuth == 0` and the right inclinations;
   3. row `n-2` has empty inclinations;
   4. `k == n-1` raises `ValueError`;
   5. an out-of-range `k` raises `IndexError`.
8. **Equivalence:** `generate_oriented_eigenvectors` gives the same `R` from the class and from its `to_numpy()` array.
9. **Fields match the internals:** the result's fields equal the internal method's tuple, for both methods (parametrized).
10. **Coverage** stays at 100% of lines and branches. Doctests, including the README, pass.
11. **The coverage gate is enforced, not just reported.** In `pyproject.toml`:
    ```toml
    [tool.coverage.run]
    branch = true
    source = ["thucyd"]

    [tool.coverage.report]
    fail_under = 100
    show_missing = true
    ```
    1. Any pytest run with `--cov` then fails below 100% of lines and branches: the CI `pytest` jobs, and local runs with `--cov`.
    2. Confirm the gate works: temporarily add an uncovered branch locally and check that the run fails. Don't commit that.
    3. Excluding code from coverage (`# pragma: no cover`) is not allowed, except on a line that genuinely can't run, such as `if TYPE_CHECKING:`. Record any exclusion and its reason under Notes.

## 6. Docs

1. **README:**
   1. the example uses `result.Vor`, `result.sign_flip_vector`, `result.orientation_angles.eigenvector_angles(0)` and the enum;
   2. the expected output matches the `ARCTAN2` default;
   3. a short paragraph on the two methods (§4.7);
   4. an **Upgrading from 1.0.0** section with the field mapping:
      - `V` → `Vor`
      - `E` → `Eor`
      - `sign_flips` → `sign_flip_vector`
      - `angles_matrix` → `orientation_angles`
      - `method` is now an enum
   5. a section on the default method changing to `arctan2`;
   6. a note that `E` must be a vector.

   Keep the 0.x tuple-to-fields mapping as well.
2. **CHANGELOG — `## 1.1.0 (date)`:**
   1. a lead line saying **1.0.0 is yanked** and 1.1.0 corrects its API;
   2. **Changed (breaking relative to 1.0.0):** the field renames, the default `arctan2`, vector-only `E`, `ValueError` for an unknown method, and the renamed parameter of `generate_oriented_eigenvectors`;
   3. **Added:** `OrientationMethod`, `OrientationAngleMatrix` with `eigenvector_angles`, `EigenvectorAngles`, the type aliases, the recorded `orient_to_first_orthant`, and input validation;
   4. **Removed:** matrix `E`, the `FutureWarning`, and `handle_eigenvalue_input`.
3. **`.claude/CLAUDE.md` conventions:**
   1. public results are frozen dataclasses in `types.py`;
   2. method choices are `StrEnum`s;
   3. public array arguments use the named aliases;
   4. inputs are checked at the public API boundary;
   5. **coverage must stay at 100% of lines and branches.** `fail_under = 100` enforces it, so a change that drops coverage fails CI.

## 7. Version and release

1. **Version 1.1.0** (`uv version 1.1.0`), and `uv lock` if needed. The classifier stays Production/Stable. Set the recipe version to `1.1.0`.
2. **MR into `master`** (`Refs #15`); merge once its pipeline is green.
3. **TestPyPI:**
   1. start a pipeline on `master` with `save_pipeline`, `ref: master` and `PUBLISH=testpypi`;
   2. watch `publish-testpypi`;
   3. in a clean venv, install `thucyd==1.1.0` from TestPyPI (with PyPI as the extra index);
   4. run the README example;
   5. check the result's 7 fields and types, `eigenvector_angles`, `print`, and that `py.typed` is installed.
4. **PyPI:**
   1. start a pipeline with `PUBLISH=pypi`;
   2. watch `publish-pypi`, then the `release` job, which creates the tag `thucyd-1.1.0` and its GitLab Release;
   3. verify from pypi.org with the same checks;
   4. confirm the tag and Release with `list_tags` / `list_releases`.
5. **Recipe `sha256`:** on `feature/issue-15.02`, set it from `https://pypi.org/pypi/thucyd/1.1.0/json` (the sdist's `digests.sha256`). MR it with `Closes #15`, and merge once green.
6. **No re-uploads:** a version uploaded to PyPI or TestPyPI can never be uploaded again. If an upload fails part-way, stop and report; don't bump the version on your own.

## 8. Done outside this session (recorded in the final report)

1. **Yank 1.0.0 on pypi.org:** the author does this in the web UI, after 1.1.0 is live. TestPyPI is optional.
2. **conda-forge, from the author's local Claude Code session with `gh`:**
   1. merge the bot's 1.1.0 feedstock PR, after copying in the GitLab reference recipe;
   2. mark 1.0.0 broken with a PR to `conda-forge/admin-requests`.

## 9. Out of scope

1. Changing internal return types or algorithms.
2. The `master` → `main` rename.

## 10. Commit sequence

**Branch `feature/issue-15.01`:**
1. `issue #15: 1.1.0 API plan; CLAUDE.md drops the active-work pointer`
2. `issue #15: type aliases, OrientationMethod, EigenvectorAngles, OrientationAngleMatrix; coverage gate at 100%`
3. `issue #15: OrientedEigensystem fields Vor/Eor/sign_flip_vector/orientation_angles; records method and orient_to_first_orthant`
4. `issue #15: orient_eigenvectors: enum default ARCTAN2, input validation, vector-only E`
5. `issue #15: generate_oriented_eigenvectors takes orientation_angles`
6. `issue #15: tests for the 1.1.0 API`
7. `issue #15: README, CHANGELOG 1.1.0, CLAUDE.md conventions`
8. `issue #15: version 1.1.0; recipe version`

**Branch `feature/issue-15.02`:**

9. `issue #15: recipe sha256 for 1.1.0`

Every commit must pass the tests and lint. Commits 2–5 may be combined if splitting them leaves the code broken in between.

## 11. Verification

1. `uv run --locked pytest --cov` passes, including doctests and the README. The `fail_under = 100` gate passes, which means 100% of lines and branches.
2. `ruff check` and `ruff format --check` are clean.
3. `uvx mypy` reports no new errors beyond those recorded in #12's Notes.
4. `grep -rnE "handle_eigenvalue_input|FutureWarning|tracking eigenvector orientation" src README.md` finds nothing.
5. The branch and MR pipelines are green.
6. 1.1.0 is verified from TestPyPI, then from PyPI, and the tag `thucyd-1.1.0` and its Release exist.

## 12. Progress checklist

To resume:
1. Read this file from the newest `feature/issue-15.*` branch (or `master` once merged).
2. Check the commits and the latest pipeline.
3. Continue from the first unticked item.

### A. Prerequisites
- [x] Issue #15 opened
- [x] 1. Plan on the branch; CLAUDE.md pointer removed
- [x] Author says go

### B. Code (branch 15.01)
- [x] 2. types and classes
- [x] 3. OrientedEigensystem redefined
- [x] 4. orient_eigenvectors
- [x] 5. generate_oriented_eigenvectors
- [x] 6. tests
- [x] 7. docs
- [x] 8. version
- [x] Verification §11.1–5
- [x] MR into `master` (`Refs #15`), green, merged

### C. Release
- [x] TestPyPI published and verified
- [x] PyPI published and verified; tag `thucyd-1.1.0` and Release exist
- [x] 9. recipe sha256 (branch 15.02); MR (`Closes #15`), green, merged

### D. Hand-off
- [x] Final report, including the §8 steps for the author and the local session

### Notes
<!-- decisions, pipeline URLs, PyPI/TestPyPI URLs, commit SHAs -->

**Decisions**
1. Go: the author said go on 2026-12-21 ("run issue #15 to completion").
2. Commit 2 ships the new types with their own tests (`tests/eigen/test_eigen_types.py`), because the `fail_under = 100` gate it adds would otherwise fail on the untested classes. `OrientedEigensystem` is unchanged in commit 2.
3. The type aliases are `TypeAlias` assignments as §3a gives them, not PEP 695 `type` statements, so that at runtime each is the plain `NDArray[...]` it names. ruff's `UP040` flags them, so `pyproject.toml` ignores `UP040` for `src/thucyd/eigen/types.py` only, with a comment.
4. `OrientationAngleMatrix` stores `np.array(values, dtype=float)`: a float copy, made read-only. `__array__` is `np.array(self.values, dtype=dtype, copy=copy)`, which follows NumPy 2's `copy` rules directly (`copy=False` raises `ValueError` when a dtype change needs a copy). `np.asarray(m)` returns the read-only `values` itself.
5. `eigenvector_angles` checks `k == n - 1` first (`ValueError`), then `0 <= k <= n - 2` (`IndexError`), so a negative `k` is an `IndexError`.
6. Magic methods and `__post_init__` carry docstrings, since ruff `D105` applies under the numpy convention.
7. `thucyd/eigen/__init__.py` imports the public names explicitly instead of `from .impl import *`; `__all__` no longer reads `impl.__all__`. This clears the third mypy error recorded in #12's Notes (`Name "impl" is not defined`). `thucyd.eigen.impl` is still reachable as the submodule.
8. Gate check (§5.11.2): with a temporary uncovered branch in `OrientationAngleMatrix.__str__`, `pytest --cov` reported 99.17% and "FAIL Required test coverage of 100.0% not reached", exit status 1. The change was reverted and not committed. No `# pragma: no cover` is used.
9. Commits 3–5 are one commit (§10 allows it): redefining `OrientedEigensystem` breaks `orient_eigenvectors` until both change, and `generate_oriented_eigenvectors`' docstring example reads the new field. To keep that commit green under the gate, it also carries the existing tests updated to the new names, the validation tests (§5.5) and the `ValueError` test for an unknown method, and the README example (the README doctest runs in pytest). Commit 6 adds the remaining §5 tests; commit 7 the rest of the README.
10. `orient_eigenvectors` coerces `V` and `E` with `np.asarray` before checking them, so lists still work. The `ValueError` for an unknown method lists `'arcsin', 'arctan2'` and is raised `from None`, hiding the enum's own error. A valid method dispatches on `method is OrientationMethod.ARCSIN`, else `ARCTAN2`; the former `RuntimeError` branch is gone.
11. mypy after commits 3–5: one error, the first of #12's three (`cursor` from `np.arange` in `orient_eigenvectors_via_arcsin_method`). The second (`cursor` in `generate_oriented_eigenvectors`) no longer reports, since the angles now come from `np.asarray`; the third was cleared in commit 2. No new errors.
12. README (commit 7): the 0.x table maps to the 1.1 fields, since 1.0.0 is yanked, and notes that the 0.x default was `arcsin`. The 1.0.0 table also lists `orient_to_first_orthant` and the renamed parameter. The CHANGELOG's "After" example passes `method="arcsin"`, so it reproduces the 1.0.0 numbers.
13. Version (commit 8): `uv version 1.1.0` also set the `thucyd` entry in `uv.lock`. The recipe version is 1.1.0; its `sha256` stays at 1.0.0's until §7.5. CHANGELOG date: 2026-12-21.

**Verification (local, Python 3.12, before the MR)**
14. §11.1: `uv run --locked pytest --cov` passes, 398 tests including the doctests and the README, 100% of lines and branches, so the `fail_under = 100` gate passes. §11.2: `ruff check` and `ruff format --check` are clean. §11.3: `uvx mypy --python-executable .venv/bin/python src/thucyd` reports 1 error, the first of #12's three (see 11); no new errors. §11.4: the grep finds nothing.

**Commits (15.01):** 50ea7f5 (2), 417ec91 (3–5), 3d0f938 (6), 1bc4be9 (7), fb21949 (8). Branch pipelines for each were green.

**MR and release**
15. §11.5: MR !11 (https://gitlab.com/thucyd-dev/thucyd/-/merge_requests/11), MR pipeline https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3229032231 green (lint, pytest 3.12/3.13/3.14, 3.15, build, secret detection). Merged with squash, as the project requires, as squash commit 472b661 plus merge commit e8605dc; the source branch was deleted.
16. TestPyPI: pipeline https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3229043784 on master (e8605dc), `PUBLISH=testpypi`; `publish-testpypi` (job 19186874761) succeeded. In a clean Python 3.12 venv, `thucyd==1.1.0` from https://test.pypi.org/simple/ (pypi.org as extra index, `--index-strategy unsafe-best-match`): the README doctest ran 13 examples, 0 failed; the result has the 7 fields with the expected types, `method is OrientationMethod.ARCTAN2`, `orient_to_first_orthant is False`; `eigenvector_angles(0)` returns an `EigenvectorAngles` whose azimuth is `values[0, 1]`; `print` shows the matrix; `generate_oriented_eigenvectors(result.orientation_angles)` equals `Vor`; `thucyd/py.typed` is installed. https://test.pypi.org/project/thucyd/1.1.0/
17. PyPI: pipeline https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3229059235 on master (e8605dc), `PUBLISH=pypi`; `publish-pypi` (job 19186983347), `release-notes` and `release` succeeded. The same checks pass with `thucyd==1.1.0` from https://pypi.org/simple/ in a fresh venv. https://pypi.org/project/thucyd/1.1.0/
18. Tag `thucyd-1.1.0` is at e8605dc, the published merge commit (`list_tags`); Release "thucyd 1.1.0" exists with the PyPI link (`list_releases`): https://gitlab.com/thucyd-dev/thucyd/-/releases/thucyd-1.1.0
19. Recipe `sha256` (15.02): sdist thucyd-1.1.0.tar.gz `6c79c6175fdfedd4bd97064d13a075e773f9f92cf03826a17ff69229d6c4ef5e`, from https://pypi.org/pypi/thucyd/1.1.0/json. (Wheel: `fb67b792cb485f40656cf23cfb2299e85ed3e2cceb752f581671cf856d8b29be`.) MR !12 (https://gitlab.com/thucyd-dev/thucyd/-/merge_requests/12, `Closes #15`) is merged once its pipeline is green; this file is ticked in the MR, before the merge.

**Left for the author (§8):** yank 1.0.0 on pypi.org; merge the conda-forge bot's 1.1.0 feedstock PR after copying in the reference recipe; mark 1.0.0 broken via `conda-forge/admin-requests`.
