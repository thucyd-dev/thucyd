# thucyd: docstrings and type hints for IDE help; release 0.3.0 to TestPyPI

GitLab issue **#12** · branch `feature/issue-12.01`

**Goal:** hovering over or completing any thucyd function in an IDE shows an accurate, complete description of what it does, what it takes and what it returns. After that, 0.3.0 is released to TestPyPI from CI. Library behaviour does not change.

---

## 1. Current state

- **`src/thucyd/eigen/impl.py`** (about 800 lines) holds every function. `orient_eigenvectors` and `generate_oriented_eigenvectors` are exported; about nine helpers are not.
- **Docstrings:**
  - most functions have one, in a near-numpy style that deviates from the standard: `V: np.ndarray` instead of `V : np.ndarray`, and defaults written as `(default: arcsin)`;
  - some have no summary on the first line;
  - none has an `Examples` section.
- **Type hints:** present on parameters, but returns are a bare `-> tuple` where the function returns a 5-tuple or a 2-tuple of arrays.
- **Module docstrings** (`thucyd/__init__.py`, `thucyd/eigen/__init__.py`, `impl.py`) are banner-style, with no content.
- **No `py.typed` marker**, so type checkers ignore the inline hints in the installed package.
- **The README** has a Python example that is never executed.
- **Version** 0.2.7. The CHANGELOG has an **Unreleased** section (from #10 and #11) that already says the next release is 0.3.0.
- **TestPyPI** already has thucyd releases 0.1.0 and 0.2.3–0.2.7. **CI has no publish job**; releases have been manual, with twine and `.pypirc`.
- **CI** accepts `web` and `api` pipelines on branches, so a pipeline started through the GitLab API on `master` runs.

## 2. Workflow and autonomy

1. **Git:**
   1. Branch `feature/issue-12.01`, cut from `master`.
   2. Changes reach `master` only through an MR.
   3. Commit messages start with `issue #12: ` and end with the `Co-Authored-By` trailer.
   4. Merge once the MR pipeline is green, with a merge commit (not squash), and delete the source branch.
   5. Release-prep work after the first merge goes on `feature/issue-12.02`.
2. **Cloud session:**
   1. Commits go through the GitLab connector (`add_commit`), whose tools are loaded with ToolSearch.
   2. After each commit, the local checkout is reset to the branch on `origin`.
3. **Do not prompt the author.**
   1. Make every reasonable decision yourself and record it under Notes.
   2. Ask only when a step is truly impossible for you, e.g. a credential or a setting that exists only in a web UI. Then say exactly what is needed, and keep doing every other step that doesn't depend on it.
4. **Progress:** ticked in the §10 checklist by committing this file.

## 3. Docstring standard (numpy style)

Every module, function and private helper in `src/thucyd/` gets a docstring with these parts, in order:

1. **Summary:** one line, in the imperative mood, ending with a period, and at most 80 characters, e.g. `Orient an eigenvector matrix to within a rotation of the identity.`
2. **Extended summary:** what the function computes and why, in a few sentences. Mathematical claims are taken from the code and from the existing docstrings and comments. Don't invent theory. Where unsure, describe what the code does.
3. **`Parameters`:**
   1. Use `name : type` with a space around the colon.
   2. Give the shape for arrays, e.g. `V : numpy.ndarray, shape (n, n)`.
   3. Write defaults as `, default "arcsin"`.
   4. Allowed values go in braces, e.g. `{"arcsin", "arctan2"}`.
4. **`Returns`:** one entry per tuple element, with its name, type, shape and meaning, in the order returned.
5. **`Raises`** and **`Warns`** for every exception or warning the function raises itself. For example, `orient_eigenvectors` raises `RuntimeError` for an unknown method and warns with `FutureWarning` for matrix eigenvalues.
6. **`See Also`** linking the related functions: the two orientation methods, and `generate_oriented_eigenvectors`.
7. **`Notes`:**
   1. Algorithm details already present in comments and docstrings, kept and tidied.
   2. LaTeX math only in `.. math::` blocks.
   3. In `orient_eigenvectors`, present `arcsin` and `arctan2` as **equally valid methods with equal weight**, used for different purposes. Remove the legacy wording that calls `arctan2` "preferred" and says `arcsin` "may be deprecated".
      1. State each method's angle range: `arcsin` gives [-pi/2, pi/2]; `arctan2` gives [-pi, pi].
      2. State that `orient_to_first_orthant` applies only to `arctan2`.
      3. Say that `"arcsin"` is the default, without implying it is better.
      4. State each method's purpose, as the author gives it:
         - **`arcsin`** is principally for **temporally sequential regressions**;
         - **`arctan2`** is for **tracking eigenvector orientation**.

         Put this in the extended summary or Notes of `orient_eigenvectors`, and give the matching one-line purpose in the docstrings of `orient_eigenvectors_via_arcsin_method` and `orient_eigenvectors_via_modified_arctan2_method`. Don't elaborate beyond what the code, comments and the two papers support.
8. **`References`** in the public functions:
   1. Damask, J. (2020), "A consistently oriented basis for eigenanalysis", *International Journal of Data Science and Analytics*, doi:10.1007/s41060-020-00227-z.
   2. Damask, J. (2024), "A consistently oriented basis for eigenanalysis: improved directional statistics", *International Journal of Data Science and Analytics*, doi:10.1007/s41060-024-00570-5 (preprint arXiv:2402.08139). The README's link to the 2024 paper is updated to the journal version too.
9. **`Examples`** in the public functions and any helper where an example clarifies use:
   1. They are runnable doctests.
   2. Use small, deterministic inputs.
   3. Call `np.set_printoptions` inside the example if the output format matters.
10. **Module docstrings:** replace the banners with a one-line summary plus a paragraph on what the module contains. The top-level `thucyd` docstring names the public entry points.

## 4. Type hints

1. Annotate every parameter and return precisely, with no bare `tuple`. For example:
   ```python
   def orient_eigenvectors(
       V: NDArray[np.floating],
       E: NDArray[np.floating],
       method: Literal["arcsin", "arctan2"] = "arcsin",
       orient_to_first_orthant: bool = False,
   ) -> tuple[NDArray[np.floating], NDArray[np.floating], NDArray[np.floating], NDArray[np.floating], NDArray[np.intp]]:
   ```
2. Use `from numpy.typing import NDArray` and `typing.Literal`. Choose dtype parameters to match what the code actually produces, e.g. `np.intp` for `argsort` indices. Use `NDArray[Any]` where the dtype genuinely varies.
3. **Annotations only.** Narrowing `method` to a `Literal` must not change the runtime check: unknown methods still raise `RuntimeError`.
4. **Add `src/thucyd/py.typed`** (empty), and confirm hatchling ships it in the wheel by listing the wheel's contents.
5. **Run a type checker once**, e.g. `uvx mypy src/thucyd`. Fix annotation errors; record anything left under Notes. Don't add a type checker to CI in this issue.

## 5. Lint and doctests

1. Add `"D"` (pydocstyle) to `[tool.ruff.lint] select`, with `[tool.ruff.lint.pydocstyle] convention = "numpy"`.
2. Add `"D"` to the `tests/**` per-file ignores: test functions don't need docstrings.
3. **Run doctests in pytest:**
   1. add `--doctest-modules` and `src` to `testpaths`;
   2. make the README's Python example run too, e.g. with `--doctest-glob="README.md"` and `README.md` in `testpaths`;
   3. fix the README example if its output no longer matches current NumPy (e.g. `array([1., -1., 1.])` spacing).
4. The coverage command and CI pytest jobs must still pass on Python 3.12–3.14.

## 6. Release 0.3.0 to TestPyPI

### 6a. CI publish job (trusted publishing, no stored tokens)

Add a `publish` stage and a `publish-testpypi` job to `.gitlab-ci.yml`:

1. **Image:** the same uv image as the other jobs.
2. **`environment: testpypi`**
3. **`id_tokens`:** `PYPI_ID_TOKEN` with `aud: testpypi`.
4. **rules:** run only when `$PUBLISH == "testpypi"`, `$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH`, and the pipeline source is `api` or `web`. It never runs on ordinary pushes or MRs.
5. **script:**
   1. `uv build`;
   2. publish with `--publish-url https://test.pypi.org/legacy/`.

   If the pinned uv supports GitLab trusted publishing natively, use `uv publish --trusted-publishing always`. Otherwise use PyPI's documented GitLab flow:
   1. exchange `$PYPI_ID_TOKEN` at `https://test.pypi.org/_/oidc/mint-token` for a short-lived API token;
   2. run `uv publish --token "$TOKEN"`.

   Check both against current uv and PyPI docs before writing the job.
6. **Prerequisite (author, one time, already requested):** a trusted publisher on test.pypi.org for project `thucyd`:
   - type GitLab;
   - namespace `thucyd-dev`;
   - project `thucyd`;
   - top-level pipeline file `.gitlab-ci.yml`;
   - environment `testpypi`.

   If publishing fails with an OIDC or trusted-publisher error, stop and tell the author exactly that. It is the one thing you cannot fix.

### 6b. Version and CHANGELOG

1. On `feature/issue-12.02`, cut from `master` after the docstring MR merges:
   1. Run `uv version --bump minor`, which sets 0.2.7 → 0.3.0.
   2. Rename the CHANGELOG's **Unreleased** heading to **0.3.0 (date)**, and add the #12 items: docstrings, type hints and `py.typed`, doctests, the TestPyPI publish job.
   3. Set `conda-forge.recipe/meta.yaml` to version `0.3.0`. Its `sha256` is filled in at the real PyPI release, not now.
   4. Run `uv lock` if the version change touches `uv.lock`.
2. MR into `master`, then merge once the pipeline is green.

### 6c. Publish and verify

1. Start a pipeline on `master` through the connector: `save_pipeline` with `ref: master` and `variables: [{key: PUBLISH, value: testpypi}]`. Watch `publish-testpypi` until it succeeds.
2. **Verify in a clean environment:**
   ```bash
   uv venv /tmp/tp && uv pip install --python /tmp/tp \
     --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ \
     thucyd==0.3.0
   /tmp/tp/bin/python -c "import thucyd, inspect; print(thucyd.__version__); print(inspect.getdoc(thucyd.eigen.orient_eigenvectors)[:400])"
   ```
   Also check that `py.typed` is installed.
3. Record the TestPyPI URL and the pipeline URL under Notes.
4. A version uploaded to TestPyPI can never be uploaded again. If the publish fails after a partial upload, stop and report; don't bump the version again on your own.

## 7. Out of scope

1. The real PyPI release. That reuses the same job with a `pypi` trusted publisher; see the follow-ups in the final report.
2. Creating a git tag. The connector can't create tags; the author tags the release.
3. An API documentation website.
4. Any change to library behaviour.

## 8. Commit sequence

**Branch `feature/issue-12.01`:**
1. `issue #12: docstrings and release plan; CLAUDE.md points at it`
2. `issue #12: module docstrings`
3. `issue #12: public function docstrings and type hints`
4. `issue #12: helper docstrings and type hints`
5. `issue #12: py.typed marker`
6. `issue #12: ruff D rules (numpy); doctests for src and README`
7. `issue #12: TestPyPI publish job (trusted publishing)`
8. `issue #12: CLAUDE.md docstring and release conventions`

**Branch `feature/issue-12.02`, after the merge:**

9. `issue #12: version 0.3.0; CHANGELOG 0.3.0`

Every commit must pass the tests and lint.

## 9. Verification

1. `uv run --locked pytest` passes on 3.12, including the doctests.
2. `ruff check` passes with `D`, and `ruff format --check` passes.
3. The type-checker run is clean, or every remaining item is listed under Notes.
4. The wheel contains `thucyd/py.typed`.
5. In a fresh venv, `help(thucyd.eigen.orient_eigenvectors)` shows the full docstring.
6. The branch and MR pipelines are green for both MRs.
7. 0.3.0 installs from TestPyPI and passes the checks in §6c.

## 10. Progress checklist

To resume:
1. Read this file from the newest `feature/issue-12.*` branch (or `master` once merged).
2. Check the commits and the latest pipeline.
3. Continue from the first unticked item.

### A. Prerequisites
- [x] Issue #12 opened
- [x] 1. Plan on the branch; CLAUDE.md points at it
- [x] Author says go
- [x] Author set up the TestPyPI trusted publisher (§6a.6); not needed until §6c

### B. Docstrings and hints (branch 12.01)
- [x] 2. module docstrings
- [x] 3. public functions
- [x] 4. helpers
- [x] 5. py.typed
- [x] 6. ruff D; doctests
- [x] 7. publish job
- [x] 8. CLAUDE.md conventions
- [x] Verification §9.1–5 done
- [x] MR into `master` (`Refs #12`), pipeline green, merged

### C. Release (branch 12.02)
- [x] 9. version 0.3.0; CHANGELOG
- [x] MR into `master` (`Closes #12`), pipeline green, merged
- [x] `publish-testpypi` pipeline succeeded
- [x] 0.3.0 installed from TestPyPI and verified (§6c)

### D. Hand-off
- [x] Final report: what changed, decisions made, anything left for the author, and the follow-ups below

### Notes
<!-- decisions, type-checker leftovers, pipeline URLs, TestPyPI URL, commit SHAs -->

- 2026-12-20: author said go and confirmed the TestPyPI trusted publisher is set up.
- Module docstrings: the two section banners inside `impl.py` were string expressions, not docstrings; they are now `#` comment banners.
- Type hints: `E` and `Eor` are `NDArray[Any]`, not `NDArray[np.floating]`, because the README passes an integer `E` and `Eor` keeps the dtype of `E`. `sign_flip_vector` from `orient_eigenvectors` is `NDArray[Any]`: floats from `arcsin`, integers from `arctan2`.
- `generate_oriented_eigenvectors`: the code comments that cite equations (3) and (4) of its Notes were swapped; they now match.
- Helper docstrings: corrected the existing ones where they disagreed with the code. `sort_eigenvectors` listed its returns in the wrong order; `handle_eigenvalue_input` omitted the `is_vector` flag; the angle solvers match the elements of `Vcol` at and *below* `cursor` (was "above"). `solve_rotation_angles_in_subdimension_via_arcsin` is not called by either orientation method (both use the arctan2 solver); its docstring says so, and the code is unchanged.
- Literal ASCII diagrams in Notes are kept as `::` literal blocks; LaTeX appears only in `.. math::` blocks.
- `py.typed`: hatchling ships it with no config change; `uv build` puts `thucyd/py.typed` in the wheel and the sdist.
- ruff `D` (numpy convention) flagged only D202 (blank line after a function docstring); `ruff check --fix` removed those blank lines.
- README doctest: each ```` ```python ```` block now ends with a blank line before the closing fence, so doctest doesn't read the fence as expected output. The README output already matched NumPy 2.5, so it is otherwise unchanged. The 2024 paper link now points at the journal version, with the arXiv preprint alongside.
- Publish job: uv 0.11.32 supports GitLab trusted publishing natively, so the job runs `uv publish --trusted-publishing always` with no curl/mint-token step. Checked against the uv binary (it names GitLab CI/CD as a supported environment) and the source of `ambient-id` 0.0.11, the crate uv uses to find the token: on GitLab it reads `<AUDIENCE>_ID_TOKEN`, with the audience upper-cased. test.pypi.org's `/_/oidc/audience` returns `testpypi`, so the ID token is named **`TESTPYPI_ID_TOKEN`** (aud `testpypi`), not `PYPI_ID_TOKEN` as §6a.3 says; under that name uv would not find it. A future real-PyPI job would use `PYPI_ID_TOKEN` (aud `pypi`). The uv docs site and the uv repository on GitHub were not reachable from the session.
- Publish job: `dependencies: []`, so it builds its own `dist/` rather than also downloading the build job's artifacts. The connector's `validate_ci_file` reported the CI file valid.
- Verification §9.1–5 (Python 3.12, NumPy 2.5.5): 332 tests pass, including the doctests and the README; `ruff check` and `ruff format --check` pass; the wheel contains `thucyd/py.typed`; in a fresh venv, `help(thucyd.eigen.orient_eigenvectors)` shows the full docstring (138 lines, through References and Examples). Coverage is 100% (statements and branches).
- Type checker (`uvx mypy --python-executable .venv/bin/python src/thucyd`, mypy 2.5.0): one annotation error, fixed (a local `angles_col` in `reduce_dimension_by_one` now carries its annotation). Three remain, none an annotation error, left because fixing them would change code:
  1. `impl.py`, `orient_eigenvectors_via_arcsin_method`: `cursor` comes from `np.arange`, so `reduce_dimension_by_one` gets a NumPy integer where its hint says `int`.
  2. `impl.py`, `generate_oriented_eigenvectors`: `cursor` is an `int` in one branch and a NumPy integer, from `np.arange`, in the other.
  3. `eigen/__init__.py`: `__all__ = impl.__all__` uses the name `impl`, which the star import binds only implicitly.

  Iterating with `range(full_dim)` would clear 1–2, and `from . import impl` would clear 3.
- MR !5 (https://gitlab.com/thucyd-dev/thucyd/-/merge_requests/5): MR pipeline https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3224981802 green (lint, pytest 3.12/3.13/3.14 and 3.15, build, secret detection); merged as 9dd1e03 with a merge commit, and the source branch was deleted. Commits on 12.01: 6cd7bb6, 404b1db, 1a31c56, 8b35789, 0ef2e96, 4ccde1b, 5fedd1a.
- 0.3.0: `uv version --bump minor` also updated the `thucyd` entry in `uv.lock`. The CHANGELOG heading carries today's date (2026-12-20). The recipe's `sha256` still belongs to 0.2.7 until the PyPI release.
- MR !6 (https://gitlab.com/thucyd-dev/thucyd/-/merge_requests/6): MR pipeline https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3224990358 green; merged as 2fe3ff5 with a merge commit, and the source branch was deleted. Release commit: e7922af. Issue #12 closed on the merge.
- Publish: pipeline https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3224997259 (API, `master` at 2fe3ff5, `PUBLISH=testpypi`) succeeded; job `publish-testpypi` https://gitlab.com/thucyd-dev/thucyd/-/jobs/19160276089 uploaded `thucyd-0.3.0-py3-none-any.whl` and `thucyd-0.3.0.tar.gz` with trusted publishing. TestPyPI: https://test.pypi.org/project/thucyd/0.3.0/
- §6c verification: in a clean venv, 0.3.0 installed from TestPyPI (with numpy 2.5.5 from PyPI); `thucyd.__version__` is `0.3.0`, `inspect.getdoc(thucyd.eigen.orient_eigenvectors)` shows the new docstring, and `thucyd/py.typed` is installed. Two things the §6c command needed:
  1. The session's network allowed test.pypi.org but not `test-files.pythonhosted.org`, where TestPyPI serves the files; that host was added to the cloud environment's allowlist, through its approval prompt.
  2. With uv, `--extra-index-url` is searched before `--index-url`, and by default uv takes a package only from the first index that has it. pypi.org has `thucyd` but not 0.3.0, so the command as written fails; it needs `--index-strategy unsafe-best-match`.
- Hand-off: checklist ticks and these Notes merged through `feature/issue-12.03`; CLAUDE.md "Active work" no longer points at this plan as in progress.

### Follow-ups for the author

1. **Tag** the release: `v0.3.0` on 2fe3ff5 (the connector can't create tags).
2. **Real PyPI release:** add a `pypi` trusted publisher on pypi.org (GitLab, `thucyd-dev/thucyd`, `.gitlab-ci.yml`, environment `pypi`), then copy `publish-testpypi` to a `publish-pypi` job with `environment: pypi`, ID token `PYPI_ID_TOKEN` (aud `pypi`, the name uv looks for), the rule `$PUBLISH == "pypi"`, and no `--publish-url`.
3. **conda-forge:** after the PyPI upload, set `sha256` in `conda-forge.recipe/meta.yaml` to the 0.3.0 sdist's hash.
4. **mypy leftovers** (Notes above): iterate `range(full_dim)` instead of `np.arange` in the two loops, and use `from . import impl` in `thucyd/eigen/__init__.py`. Both change code, so they were out of scope here.
5. **Plan template:** the §6c install command needs `--index-strategy unsafe-best-match` under uv.
