# thucyd 1.0.0: dataclass result for `orient_eigenvectors`; release to TestPyPI and PyPI

GitLab issue **#13** · branch `feature/issue-13.01`

**Goal:** the public API returns a named, frozen dataclass instead of a 5-tuple, so fields can be added or reordered later without breaking callers. This is a breaking change, released as **1.0.0** to TestPyPI and then PyPI. The internal functions and algorithms are not changed.

---

## 1. Current state (0.3.0)

1. **Public API** (`thucyd.eigen.__all__`): `orient_eigenvectors` and `generate_oriented_eigenvectors`.
2. **`orient_eigenvectors(V, E, method="arcsin", orient_to_first_orthant=False)`** returns a 5-tuple `(Vor, Eor, sign_flip_vector, theta_matrix, sort_indices)`.
   - It is built by the internal `orient_eigenvectors_via_arcsin_method` or `orient_eigenvectors_via_modified_arctan2_method`, which also return that tuple.
   - Callers unpack it by position, e.g. `Vor, Eor, signs, thetas, _ = thucyd.eigen.orient_eigenvectors(V, E)` in the README.
3. **`generate_oriented_eigenvectors(angles_matrix, kth_eigenvector=None)`** returns one matrix, not a tuple, so it is unchanged.
4. **Docs and tooling:**
   - Docstrings are numpy style, checked by ruff `D`.
   - Doctests run over `src/` and the README.
   - Type hints are complete, and `py.typed` ships.
5. **Release:** 0.3.0 is on TestPyPI through the `publish-testpypi` CI job, which uses trusted publishing with `TESTPYPI_ID_TOKEN` and aud `testpypi`. PyPI's latest is 0.2.7.
6. **Default branch:** `master`. It stays `master` here; the rename to `main` is deferred, and `master` must not be deleted, because PyPI pages link `raw/master/...`.

## 2. Workflow and autonomy

1. **Git:**
   1. Branch `feature/issue-13.01`, cut from `master`.
   2. Changes reach `master` only through an MR.
   3. Commit messages start with `issue #13: ` and end with the `Co-Authored-By` trailer.
   4. Merge when the MR pipeline is green, with a merge commit (not squash), and delete the source branch.
   5. Use `feature/issue-13.02` for the post-release recipe update (§7.5).
2. **Cloud session:**
   1. Commits go through the GitLab connector (`add_commit`), whose tools are loaded with ToolSearch.
   2. After each commit, reset the local checkout to the branch on `origin`.
3. **Do not prompt the author.**
   1. Decide everything yourself and record decisions under Notes.
   2. Ask only when a step is truly impossible for you, e.g. a credential or a setting that exists only in a web UI. Then say exactly what is needed.
4. **Progress:** tick the §11 checklist by committing this file.

## 3. The dataclass

Create a new module, `src/thucyd/eigen/types.py`:

```python
@dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class OrientedEigensystem:
    """Result of `orient_eigenvectors`: an eigensystem cast into an oriented basis."""

    V: NDArray[np.floating]                  # oriented eigenvector matrix (was Vor), shape (n, n)
    E: NDArray[Any]                          # eigenvalues aligned with V's columns (was Eor), shape (n,)
    sign_flips: NDArray[Any]                 # +/-1 applied to the sorted V's columns (was sign_flip_vector), shape (n,)
    angles_matrix: NDArray[np.floating]      # upper-triangular Givens angles (was theta_matrix), shape (n, n)
    sort_indices: NDArray[np.intp]           # Vsort = V_in[:, sort_indices], shape (n,)
    method: Literal["arcsin", "arctan2"]     # which orientation method produced this result
```

1. **Why each option:**
   - **`frozen=True`:** results are values; fields can't be reassigned by accident. The arrays themselves stay ordinary NumPy arrays.
   - **`kw_only=True`:** construction is by keyword only, so fields can be reordered or added later without breaking anyone who builds one.
   - **`slots=True`:** a fixed attribute set, so typos raise `AttributeError` and IDE completion is exact.
   - **`eq=False`:** the generated `__eq__` would compare NumPy arrays with `==` and raise "truth value of an array is ambiguous". Identity equality is the honest default.
2. **Field names:**
   - `V` and `E` match the inputs and the math notation (ruff's `N` rules are off).
   - `angles_matrix` matches the parameter of `generate_oriented_eigenvectors`, so `generate_oriented_eigenvectors(result.angles_matrix)` reads naturally.
   - `method` is new: it records which method produced the result.
3. **No tuple compatibility:** no `__iter__` and no `__getitem__`. Positional unpacking would freeze the field order again, which is what this change exists to remove. 1.0.0 is a clean break, documented in the CHANGELOG and README (§6).
4. **Docstring:** a full numpy-style class docstring with an `Attributes` section (name, type, shape, meaning), `See Also` and an `Examples` doctest.
5. **Exports:** export `OrientedEigensystem` from `thucyd.eigen`, adding it to `__all__`.

## 4. API change

1. **`orient_eigenvectors`** returns `OrientedEigensystem`:
   1. call the internal method function exactly as now;
   2. build the dataclass from its tuple, by keyword;
   3. set `method` to the method used.

   The signature, the arguments, the `RuntimeError` for an unknown method and the `FutureWarning` for matrix `E` are all unchanged.
2. **Return annotation and docstring:** annotate `-> OrientedEigensystem`. `Returns` gets one entry naming the class; the field details live in the class docstring. Update `Examples` to use the fields.
3. **Method wording:**
   1. Present `"arcsin"` and `"arctan2"` as equally valid methods with equal weight, for different purposes. Use the author's wording exactly:
      - **`arcsin`** is principally for **temporally sequential regressions**;
      - **`arctan2`** is for **temporally sequential covariance analysis**.
   2. Replace the 0.3.0 wording ("for tracking eigenvector orientation") wherever it appears: the docstrings of `orient_eigenvectors`, `orient_eigenvectors_via_modified_arctan2_method` and `OrientedEigensystem`, and the README.
4. **Internals unchanged:**
   - `orient_eigenvectors_via_arcsin_method` and `orient_eigenvectors_via_modified_arctan2_method` keep returning their tuples;
   - every other helper stays as is, including `solve_rotation_angles_in_subdimension_via_arcsin`, which **must stay**.
5. **`generate_oriented_eigenvectors`:** unchanged. Its docstring's `See Also` and `Examples` show `generate_oriented_eigenvectors(result.angles_matrix)`.
6. **`thucyd/__init__.py` docstring:** names `OrientedEigensystem` among the public entry points.

## 5. Tests

1. Update every test that calls `orient_eigenvectors` and unpacks a tuple to use the fields. Tests of the internal functions keep their tuples.
2. **New tests for the dataclass:**
   1. `orient_eigenvectors` returns an `OrientedEigensystem`;
   2. its fields equal the internal method's tuple, element by element (`np.testing`), for both methods, parametrized;
   3. `method` is recorded correctly;
   4. assigning to a field raises `dataclasses.FrozenInstanceError`;
   5. positional construction raises `TypeError`, because it is keyword-only;
   6. the instance has no `__dict__`, because of slots.
3. Coverage stays at 100% of lines and branches.

## 6. Version, CHANGELOG, README

1. **Version:** `uv version --bump major`, which sets 0.3.0 → **1.0.0**. Also:
   - change the classifier from `Development Status :: 4 - Beta` to `Development Status :: 5 - Production/Stable`;
   - run `uv lock` if the version change touches `uv.lock`.
2. **CHANGELOG — `## 1.0.0 (date)`:**
   1. A **Breaking** heading: `orient_eigenvectors` returns `OrientedEigensystem` instead of a tuple.
   2. A migration table, old tuple position → new field:
      - `Vor` → `V`
      - `Eor` → `E`
      - `sign_flip_vector` → `sign_flips`
      - `theta_matrix` → `angles_matrix`
      - `sort_indices` → `sort_indices`
   3. A before/after code snippet.
   4. **Added:** the `method` field; `OrientedEigensystem` exported from `thucyd.eigen`; the PyPI publish job.
   5. **Changed:** the method descriptions (§4.3) and the Production/Stable status.
3. **README:**
   1. The example uses the new API, e.g. `result = thucyd.eigen.orient_eigenvectors(V, E)`, then `result.V` and `result.sign_flips`. It stays a doctest that passes.
   2. A short **Upgrading from 0.x** section with the field mapping.
   3. A one-paragraph description of the two methods, using the §4.3 wording.
   4. Badges stay; the `raw/master` image and badge URLs stay, because `master` remains the default branch.
4. **Conda recipe** (`conda-forge.recipe/meta.yaml`): version `1.0.0`. Its `sha256` is filled in after the PyPI upload (§7.5).
5. **`.claude/CLAUDE.md`:** in the conventions, note that public API results are frozen, keyword-only dataclasses in `thucyd/eigen/types.py`.

## 7. Release

### 7.1 CI: `publish-pypi` job

Add a `publish-pypi` job next to `publish-testpypi`, identical except for:

1. `environment: pypi`;
2. `id_tokens: PYPI_ID_TOKEN` with `aud: pypi`. uv finds the token as `<AUDIENCE>_ID_TOKEN`, as recorded in #12's Notes;
3. the rule `$PUBLISH == "pypi"`, plus the same default-branch and `api`/`web` source conditions;
4. `uv publish --trusted-publishing always`, with no `--publish-url`, so it goes to pypi.org.

Check the file with `validate_ci_file`.

**Assumption:** the author's pypi.org trusted publisher is GitLab, namespace `thucyd-dev`, project `thucyd`, file `.gitlab-ci.yml`, environment `pypi`. If the PyPI publish fails with a trusted-publisher or OIDC error, stop and tell the author exactly that, and which fields to check. That is the only blocker you can't fix.

### 7.2 Merge, then TestPyPI

1. Open the MR into `master` (`Refs #13`), and merge it once its pipeline is green.
2. Start a pipeline on `master` with `save_pipeline`, `ref: master` and `PUBLISH=testpypi`. Watch `publish-testpypi` until it succeeds.
3. **Verify in a clean venv:**
   ```bash
   uv venv /tmp/tp && uv pip install --python /tmp/tp \
     --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ thucyd==1.0.0
   ```
   Then:
   - run the README example against the installed package;
   - check that `orient_eigenvectors` returns an `OrientedEigensystem` with the six fields;
   - check that `py.typed` is present.

### 7.3 PyPI

Only after §7.2 passes:

1. Start a pipeline on `master` with `PUBLISH=pypi`. Watch `publish-pypi` until it succeeds.
2. Verify in a fresh venv from pypi.org: `uv pip install thucyd==1.0.0`, then the same checks as §7.2.3.
3. **A version uploaded to PyPI or TestPyPI can never be uploaded again.** If an upload fails part-way, stop and report; don't bump the version on your own.

### 7.4 Tag and GitLab Release (from CI)

The connector can't create tags, so CI does it.

1. **Add a `release` job** in a new `release` stage, after `publish`:
   1. `needs: [publish-pypi]`, so it runs only after the PyPI upload succeeds;
   2. the same rules as `publish-pypi` (`$PUBLISH == "pypi"`, default branch, `api`/`web` source).
2. **What it does:** it uses GitLab's `release:` keyword, with:
   - `tag_name: thucyd-$VERSION`, matching the existing `thucyd-0.2.7` style;
   - `ref: $CI_COMMIT_SHA`;
   - `name: thucyd $VERSION`;
   - `description`: the CHANGELOG's section for `$VERSION`;
   - a link to the PyPI release page.
3. **How it gets the version and notes:**
   1. Read `$VERSION` with `uv version --short` in an earlier step or job, passed on as a dotenv artifact.
   2. Extract the CHANGELOG section in that same step, also as a dotenv value or a file.
4. **Image:** use the image GitLab currently documents for the `release:` keyword (`release-cli`, or `glab`, which replaces it in newer GitLab versions). Check the current docs, and check the file with `validate_ci_file`.
5. **Permissions:** the job token creates the tag and the Release. If that fails on permissions, e.g. a protected-tag rule, stop and tell the author exactly which setting to change.
6. **Verify:** `list_tags` shows `thucyd-1.0.0` at the merge commit that was published, and `list_releases` shows the Release with its notes.

### 7.5 Recipe `sha256`

1. On `feature/issue-13.02`, set `sha256` in `conda-forge.recipe/meta.yaml` to the 1.0.0 sdist's hash, taken from `https://pypi.org/pypi/thucyd/1.0.0/json` (`digests.sha256` of the sdist).
2. MR it with `Closes #13`, and merge once green.

## 8. Out of scope

1. Removing support for matrix `E`, which has had a `FutureWarning` since 0.2.3. That is a separate decision.
2. Changing the internal functions' return types.
3. The conda-forge feedstock PR, which needs the one-time hatchling / `python_min` edit (the author, on GitHub).
4. The `master` → `main` rename.

## 9. Commit sequence

**Branch `feature/issue-13.01`:**
1. `issue #13: dataclass and 1.0.0 release plan; CLAUDE.md points at it`
2. `issue #13: OrientedEigensystem dataclass in thucyd.eigen.types`
3. `issue #13: orient_eigenvectors returns OrientedEigensystem; method wording`
4. `issue #13: tests for the dataclass API`
5. `issue #13: README example, upgrading section and method descriptions`
6. `issue #13: publish-pypi and release jobs (trusted publishing; tag and GitLab Release)`
7. `issue #13: version 1.0.0; CHANGELOG 1.0.0; recipe version; CLAUDE.md conventions`

**Branch `feature/issue-13.02`:**

8. `issue #13: recipe sha256 for 1.0.0`

Every commit must pass the tests and lint.

## 10. Verification

1. `uv run --locked pytest` passes on 3.12, including doctests and the README. Coverage is 100% of lines and branches.
2. `ruff check` and `ruff format --check` are clean.
3. `uvx mypy` reports no new errors beyond the three recorded in #12's Notes.
4. `grep -rn "tracking eigenvector orientation" src README.md` finds nothing.
5. The branch and MR pipelines are green.
6. 1.0.0 is installed and checked from TestPyPI (§7.2), then from PyPI (§7.3).
7. The tag `thucyd-1.0.0` and its GitLab Release exist (§7.4).

## 11. Progress checklist

To resume:
1. Read this file from the newest `feature/issue-13.*` branch (or `master` once merged).
2. Check the commits and the latest pipeline.
3. Continue from the first unticked item.

### A. Prerequisites
- [x] Issue #13 opened
- [x] 1. Plan on the branch; CLAUDE.md points at it
- [x] Author says go

### B. Code (branch 13.01)
- [x] 2. dataclass
- [x] 3. API returns the dataclass; method wording
- [x] 4. tests
- [x] 5. README
- [x] 6. publish-pypi and release jobs
- [x] 7. version, CHANGELOG, recipe version, CLAUDE.md
- [x] Verification §10.1–5
- [x] MR into `master` (`Refs #13`), green, merged

### C. Release
- [x] `publish-testpypi` succeeded; 1.0.0 verified from TestPyPI
- [x] `publish-pypi` succeeded; 1.0.0 verified from PyPI
- [x] `release` job succeeded; tag `thucyd-1.0.0` and GitLab Release verified
- [x] 8. recipe sha256 (branch 13.02); MR (`Closes #13`), green, merged

### D. Hand-off
- [x] Final report: what changed, decisions, and what's left for the author (the feedstock PR)

### Notes
<!-- decisions, pipeline URLs, TestPyPI/PyPI URLs, commit SHAs -->

**Decisions (13.01)**
1. Author said go on 2026-12-21; the run was autonomous from then on.
2. `ruff format` (0.17) formats Markdown code blocks, and the plan's `OrientedEigensystem` block failed `ruff format --check`: pipelines 79 (aec048d) and 80 (81056d4) on this branch failed lint. `[tool.ruff.format] exclude = ["docs/development/*.md"]` in `pyproject.toml`, in commit 2 (bdd45e9), fixes it. Plans quote code as written; README and src stay formatted.
3. Commit 3 (ac3f512) also moves the README example to the new API, because the README is a doctest and every commit must pass. Its README edit covered only the first two lines of the example, so pipeline 82 failed the README doctest. The connector can't rewrite history, so bb662db completes it right after. Every later commit passes.
4. §5.1 needed no edits: no test unpacked the public tuple; they all call the internal functions, which keep their tuples. The new tests are in `tests/eigen/test_eigen_types.py` (19 cases), mirroring `types.py`. Besides §5.2 they check that the result is not iterable or indexable, compares by identity, keeps the field order, and is exported.
5. `orient_eigenvectors` annotates its local `result` with a tuple type both methods match; without it mypy reported a fourth error (the arcsin and arctan2 sign-flip dtypes differ). mypy now reports exactly the three errors from #12's Notes.
6. `OrientedEigensystem`'s summary line is shortened to "Result of `orient_eigenvectors`: an eigensystem in an oriented basis." so it fits in 80 columns.
7. Release job: GitLab's docs (`doc/ci/yaml/_index.md`, read from the gitlab-org/gitlab repo, since docs.gitlab.com is not reachable from the session) document `registry.gitlab.com/gitlab-org/cli:latest` (glab) for the `release:` keyword; release-cli is being migrated away from. The image is used as documented, `:latest`.
8. The version and notes come from a separate `release-notes` job in the `publish` stage (uv image, same rules as `publish-pypi`): `VERSION` as a dotenv report, the CHANGELOG section as `release-notes.md`, used as `release:description`. So `release` has `needs: [publish-pypi, release-notes]`; it still runs only after the PyPI upload succeeds. The Release links to `https://pypi.org/project/thucyd/$VERSION/`.
9. The recipe keeps the 0.3.0 `sha256` until §7.5, as planned.
10. CHANGELOG date: 2026-12-21.

**Commits (13.01):** bdd45e9 (2), ac3f512 + bb662db (3), 1b27ca4 (4), 8cf3533 (5), f5abffe (6), 8ef652c (7).

**Verification and release**
11. §10.1–4 passed locally on 3.12 (352 tests including doctests and the README, 100% lines and branches; ruff clean; mypy: the three #12 errors only; no "tracking eigenvector orientation"). §10.5: MR !8 pipeline 90 green (lint, pytest 3.12/3.13/3.14, 3.15, build, secret detection).
12. **Squash, by the author's decision.** The project now requires squashing on merge (MR !8 was refused with "This project requires squashing commits when merge requests are accepted"; the #12 MRs merged unsquashed). The author said to use squash commits and drop §2.1.4's "not squash". !8 merged as squash commit af917e5 plus merge commit 3c5dfae; the source branch was deleted.
13. TestPyPI: pipeline 3226147326 on master (3c5dfae), `PUBLISH=testpypi`; `publish-testpypi` succeeded. Installed in a clean venv from https://test.pypi.org/simple/ (pypi.org as extra index, `--index-strategy unsafe-best-match`): README doctest 8 examples, 0 failed; `OrientedEigensystem` with the six fields; `py.typed` present.
14. PyPI: pipeline 3226159765 on master (3c5dfae), `PUBLISH=pypi`; `publish-pypi`, `release-notes` and `release` succeeded; trusted publishing worked first time. `uv pip install thucyd==1.0.0` from pypi.org in a fresh venv: same checks pass. https://pypi.org/project/thucyd/1.0.0/
15. Tag `thucyd-1.0.0` is at 3c5dfae, the published merge commit; Release "thucyd 1.0.0" has the CHANGELOG 1.0.0 section as notes and the PyPI link: https://gitlab.com/thucyd-dev/thucyd/-/releases/thucyd-1.0.0
16. Recipe `sha256` (13.02): sdist thucyd-1.0.0.tar.gz `a1af1b5dde38193a928fa83428fdc7ac6a9daa1d22001541da5becb1d845bc99`, from https://pypi.org/pypi/thucyd/1.0.0/json.

**Left for the author:** the conda-forge feedstock PR for 1.0.0, with the one-time hatchling / `python_min` edit (§8.3).
