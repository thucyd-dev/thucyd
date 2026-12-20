# thucyd: packaging, dev environment, lint and CI modernization

GitLab issue **#10** · branch `feature/issue-10.01`

This modernizes the build, dev environment and CI, starting from the released 0.2.7 code. The library code and its public API are unchanged; library changes come in later issues. There is no conda anywhere in the dev, test or CI path. PyPI is the primary distribution channel and conda-forge is secondary (§10).

---

## 1. Current state

- **Packaging:** metadata lives in `setup.py`. `pyproject.toml` has only `bumpversion` and `black` config, and no `[build-system]`.
- **Python and NumPy:** declares `>=3.7` with classifiers for 3.7–3.12, and `numpy>=1.23`.
- **CI:** a `continuumio/miniconda3` image that runs `conda update` on every pipeline, then `unittest` + `coverage`. flake8 is installed but never run. The last pipeline ran in Apr 2024.
- **Tests:** they import `from src.thucyd...`, so they run against the source tree, not the installed package.
- **Release metadata:** the CHANGELOG stops at 0.2.6, although 0.2.7 is released. The `sha256` in `conda-forge.recipe/meta.yaml` doesn't match the 0.2.7 sdist on PyPI.
- **Default branch:** `master`, protected.

## 2. Workflow

1. **Git conventions:**
   1. Branch `feature/issue-10.01`, cut from `master`.
   2. Changes reach `master` only through an MR.
   3. Commit messages start with `issue #10: ` and end with the `Co-Authored-By` trailer.
2. **Progress:** recorded in the §13 checklist of this file. Ticking an item means committing the updated file to the branch.
3. **Cloud session:**
   1. The repo is public, so a session clones it directly: `git clone https://gitlab.com/thucyd-dev/thucyd.git`.
   2. A cloud session's built-in `git push` works only for GitHub. Commits therefore go through the GitLab connector (`add_commit`).
   3. Alternatively, a project access token stored as a network secret for `gitlab.com` allows a plain `git push` over HTTPS.
4. **Local:** use a separate clone with SSH push.
5. **One venv:** `~/venvs/venv-thucyd`, shared by all checkouts. thucyd is installed into it in editable mode, so it imports from whichever checkout last ran `make-venv`. Run `scripts/make-venv` again in a checkout to point the venv at it.

## 3. Target layout

```
thucyd/
├── pyproject.toml               # single source of truth
├── uv.lock                      # committed, universal lock
├── .python-version              # 3.12
├── venv -> ~/venvs/venv-thucyd  # symlink, gitignored
├── .envrc                       # direnv: tells uv where the venv is (§5)
├── scripts/make-venv            # build / rebuild / upgrade the venv (§5)
├── Dockerfile                   # reproduces the CI environment (§8)
├── .dockerignore
├── .gitignore                   # + venv, .venv, .uv-cache
├── .gitlab-ci.yml               # uv-based (§7)
├── .claude/CLAUDE.md            # working rules for coding agents; project skills go in .claude/skills/
├── docs/development/modernization-plan.md
├── conda-forge.recipe/meta.yaml # reference copy of the feedstock recipe (§10)
├── src/thucyd/...
└── tests/...
```

**Deleted:**
- `setup.py` and `MANIFEST.in`
- the `[tool.black]` and `[tool.bumpversion]` sections of `pyproject.toml`

**Unchanged:** `.pypirc-template` and the manual release process. Automated publishing is a follow-up (§11).

## 4. `pyproject.toml`

Runtime dependencies are the `dependencies` array inside `[project]`, and dev tools go in `[dependency-groups]`. Dependencies are listed by **name only, with no versions**. `pyproject.toml` says *what* thucyd needs; `uv lock` decides *which versions*, always the newest that satisfy everything, and writes them to `uv.lock`. A version constraint goes in only when the code needs it, with a comment saying why.

`uv add <pkg>` writes a `>=` version by default, so dependencies are added by editing this file directly, followed by `uv lock`.

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "thucyd"
version = "0.2.7"
description = "Reference library for advanced eigenanalysis."
readme = "README.md"
license = "Apache-2.0"
license-files = ["LICENSE"]
authors = [{ name = "Jay Damask", email = "jaydamask@buell-lane-press.co" }]
requires-python = ">=3.12"
keywords = ["eigenanalysis"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Science/Research",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3 :: Only",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: Python :: 3.14",
    "Topic :: Scientific/Engineering",
]
dependencies = [
    "numpy",                    # only runtime dependency
]

[project.urls]
Homepage = "https://gitlab.com/thucyd-dev/thucyd"
Changelog = "https://gitlab.com/thucyd-dev/thucyd/-/blob/master/CHANGELOG.md"
Issues = "https://gitlab.com/thucyd-dev/thucyd/-/issues"

[dependency-groups]
dev = [
    "pytest",                   # test runner; collects the unittest.TestCase classes as-is
    "pytest-cov",               # coverage reports for CI and MR widgets
    "ruff",                     # lint + format
]

[tool.ruff]        # §6
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--import-mode=importlib"
```

- **Single version source.** `src/thucyd/__init__.py` reads the version at runtime with `importlib.metadata.version("thucyd")`. Bump it with `uv version --bump patch|minor|major`.
- **Version at release.** The version stays 0.2.7 during this work. The first release after it should be **0.3.0**: raising the Python floor from 3.7 to 3.12 is a breaking change for users even though the API is untouched.
- **hatchling:** mature, packaged on conda-forge, handles `src/` layout without config, and needs no `MANIFEST.in`.

## 5. Lock and venv

`uv lock` writes `uv.lock`, a single universal lock across platforms and Python versions. It is committed, and CI fails if it is stale (`uv lock --check`).

`scripts/make-venv [--recreate] [--upgrade]`:

1. Checks that `uv` is installed; if not, it prints the install command.
2. Sets `UV_PROJECT_ENVIRONMENT=$HOME/venvs/venv-thucyd`.
3. Sets `UV_PYTHON_PREFERENCE=only-managed`, so uv builds on its own standalone CPython 3.12 and never on a system or conda Python.
4. With `--upgrade`, runs `uv lock --upgrade` (moves every pin in `uv.lock` to the latest release) before syncing; without it, runs `uv sync --locked`.
5. Creates the symlink: `ln -sfn ~/venvs/venv-thucyd venv`.

**`.envrc`.** uv's project commands (`uv add`, `uv sync`, `uv run`, `uv lock`) look for a directory named `.venv`. They ignore both the `venv/` symlink and whatever venv is activated. A two-line direnv `.envrc` exports `UV_PROJECT_ENVIRONMENT` and `UV_PYTHON_PREFERENCE` on `cd`, so hand-typed uv commands use the same venv instead of creating `.venv/`. Without direnv the script still works; only hand-typed uv commands are affected.

## 6. Ruff (replaces black + flake8)

These settings match the current black config: line length **80** and double quotes.

```toml
[tool.ruff]
line-length = 80                 # matches the former [tool.black] line-length
target-version = "py312"

[tool.ruff.lint]
select = [
    "E", "W",                    # pycodestyle
    "F",                         # pyflakes
    "I",                         # import sorting
    "B",                         # bugbear
    "UP",                        # pyupgrade to the 3.12 floor
    "NPY",                       # numpy deprecations
]
```

- **`N` (naming) stays off.** Math-style names such as `V` and `E` are deliberate.
- **The reformat should be small.** Ruff's formatter matches black, so formatting at the same 80 columns should change little. The `UP` autofixes go in their own commit. If either commit turns out large, its SHA goes into `.git-blame-ignore-revs`.
- **README:** the black badge is replaced with a ruff badge.

## 7. GitLab CI (`.gitlab-ci.yml`)

```yaml
workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "web"
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
    - if: $CI_COMMIT_TAG
```

**When pipelines run:**
1. Pushing to a branch runs a branch pipeline.
2. Opening an MR runs an MR pipeline, which replaces the branch pipeline so jobs don't run twice.
3. Merging to the default branch, pushing a tag, or a manual *Run pipeline* also runs one.
4. The rules use `$CI_DEFAULT_BRANCH`, never a literal branch name, so a later `master` → `main` rename needs no CI change.

| Stage | Job | What |
|---|---|---|
| lint | `lint` | `uv lock --check`; `ruff check`; `ruff format --check` |
| test | `pytest` × {3.12, 3.13, 3.14} | `parallel: matrix` over `ghcr.io/astral-sh/uv:<pinned>-python3.X-bookworm-slim`; `uv sync --locked`; pytest with JUnit and Cobertura coverage reports; coverage regex kept for the badge |
| build | `build` | `uv build` builds the sdist and wheel; the wheel is installed into a clean env and imported as a smoke test; both are saved as artifacts |
| security | `secret_detection` | GitLab template |

- **uv version:** pinned once, in a CI variable.
- **Cache:** `UV_CACHE_DIR` is cached with a key on `uv.lock`, and `uv cache prune --ci` runs at the end of each job.
- **Python 3.15:** joins the matrix as `allow_failure` if NumPy publishes 3.15 wheels.
- **Validation:** the file is checked with GitLab's CI lint (`validate_ci_file`) before each push.

## 8. Docker

CI uses the official uv images directly. The `Dockerfile` reproduces the CI environment locally:

```bash
docker build -t thucyd .
docker run --rm thucyd pytest
```

It follows uv's two-layer pattern:
1. Sync dependencies from `uv.lock` only (`--no-install-project`), so that layer is rebuilt only when the lock changes.
2. Copy the source and sync again.

The venv in the image is at `/opt/venv-thucyd`. `.dockerignore` adds `venv`, `.venv` and `.uv-cache`.

## 9. Tests

- Change `from src.thucyd...` to `from thucyd...` in `tests/eigen/test_eigen_impl.py`.
- Run the tests with pytest, which collects the existing `unittest.TestCase` classes unchanged.
- The `tests/__init__.py` files can stay; `--import-mode=importlib` makes them harmless.

## 10. conda-forge compatibility (secondary channel)

conda-forge builds from the PyPI sdist through `conda-forge/thucyd-feedstock`. When a new version reaches PyPI, the feedstock's bot opens a version-bump PR automatically. To keep thucyd conda-friendly:

1. **Stay pure Python (`noarch: python`).** No compiled extensions.
2. **Only depend on packages that conda-forge carries.** numpy does. Check before adding any new runtime dependency.
3. **Keep uv dev-only.** Nothing at runtime or build time may need it; hatchling is the only build requirement.
4. **One-time feedstock change for the first hatchling-built release:**
   - add `hatchling` to `host`;
   - switch to conda-forge's `python_min` convention: `python >={{ python_min }}` in `host` and `run`, and `python_min: "3.12"` in the recipe context;
   - keep `run` dependencies unversioned, mirroring `pyproject.toml`.

   The bot's PR won't do this, so it needs one manual edit before merging.
5. **`conda-forge.recipe/meta.yaml`** is the reference copy of the feedstock recipe:
   - it is updated to the items above;
   - its `sha256` is corrected at release time;
   - when the feedstock migrates to the v1 `recipe.yaml` format (rattler-build), this copy is ported too.

## 11. Out of scope (follow-up issues)

1. **The 1.0.0 library changes:**
   1. `orient_eigenvectors` returns an `EigenStructure` object instead of a tuple;
   2. `E` is renamed `evals`, and only a vector is accepted;
   3. a method enum replaces the method string;
   4. a new `thucyd.types` subpackage;
   5. a `thucyd.plot` module, which is unfinished.

   They will be ported on top of this work.
2. **Renaming the default branch from `master` to `main`.** `master` stays frozen and protected until the next release, so README image links on existing PyPI release pages keep working.
3. **Automated publishing:** `uv publish` on tag, using PyPI trusted publishing. This would retire `.pypirc-template`.

## 12. Commit sequence

1. `issue #10: pyproject to PEP 621 + hatchling; drop setup.py, MANIFEST.in`
2. `issue #10: single-source version via importlib.metadata`
3. `issue #10: tests import installed package; pytest config`
4. `issue #10: uv.lock, .python-version, make-venv, .envrc, gitignore`
5. `issue #10: ruff config; remove black config`
6. `issue #10: ruff format`
7. `issue #10: ruff check autofixes`
8. `issue #10: Dockerfile + dockerignore`
9. `issue #10: CI on uv images`
10. `issue #10: conda-forge recipe for hatchling / python_min`
11. `issue #10: README badges; CHANGELOG entries for 0.2.7 and Unreleased`

### Verification before the MR

1. `make-venv` builds `~/venvs/venv-thucyd`, and the `venv` symlink resolves to it.
2. pytest passes on 3.12.
3. `ruff check` and `ruff format --check` are clean.
4. `uv build` succeeds, and the built wheel imports in a clean env.
5. `docker build` succeeds and pytest passes inside the container.
6. The branch pipeline is green.

## 13. Progress checklist

To resume:
1. Read this file from `feature/issue-10.01`.
2. Check the branch's commits and its latest pipeline.
3. Continue from the first unticked item.

### A. Prerequisites
- [x] Issue #10 opened
- [x] Branch `feature/issue-10.01` with this plan and `.claude/CLAUDE.md`
- [x] Author approves the plan and says go

### B. Setup
- [x] Repo cloned (cloud session or local)
- [x] `uv python install 3.12` works
- [x] Docker daemon usable (`docker info`); if not, check 5 is done on another machine — after starting `dockerd` in the cloud session

### C. Commits (§12)
- [x] 1. pyproject to PEP 621 + hatchling; drop setup.py, MANIFEST.in — `1513d27`
- [x] 2. single-source version — `65742a6`
- [x] 3. tests import installed package; pytest config — `3df9d67`
- [x] 4. uv.lock, .python-version, make-venv, .envrc, gitignore — `dd4021c`
- [x] 5. ruff config; remove black config — `7112b1a`
- [x] 6. ruff format — no commit: `ruff format` changed nothing
- [x] 7. ruff check autofixes — `1d7771e`
- [x] 8. Dockerfile + dockerignore — `2d876ac`
- [x] 9. CI on uv images — `02b2f73`
- [x] 10. conda-forge recipe — `5ad2ede`
- [x] 11. README badges; CHANGELOG — `b74c297`
- [x] `.git-blame-ignore-revs` added, if commit 6 or 7 is large — not needed: no commit 6, and commit 7 is small (2 files, ~20 lines)

### D. Verification (§12)
- [x] 1. `make-venv` builds the venv; `venv` symlink resolves
- [x] 2. pytest passes on 3.12 (21 passed, 1119 subtests)
- [x] 3. `ruff check` + `ruff format --check` clean
- [x] 4. `uv build` succeeds; wheel imports in a clean env
- [x] 5. `docker build` succeeds; pytest passes in the container — on `master` at `726ef41`: 21 passed, Python 3.12.13, thucyd 0.2.7

### E. GitLab
- [x] `.gitlab-ci.yml` passes `validate_ci_file`
- [x] Branch pipeline green: lint, pytest 3.12/3.13/3.14, build, secret_detection — [#34](https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3223483960)
- [x] MR opened into `master` with `Closes #10` — [!1](https://gitlab.com/thucyd-dev/thucyd/-/merge_requests/1)
- [x] MR pipeline green — [#37](https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3223492569), all 7 jobs including `secret_detection`

### F. Hand-off
- [x] Report to the author, including deviations from this plan — in the cloud session, 2026-12-20, and in the MR description
- [x] Author approves; merge through the MR — the author authorized the merge on 2026-12-20; merged into `master` with `accept_merge_request` (source branch deleted) once this commit's MR pipeline is green

### Notes
<!-- deviations, blockers, pipeline URLs, commit SHAs -->

- **Cloud session, 2026-12-20.** Commits are made with the GitLab connector (`add_commit`); the local checkout is reset to `origin/feature/issue-10.01` after each.
- **Docker (D.5, done after the merge on branch `feature/issue-10.02`).** At first no daemon was running in the cloud session, so D.5 was skipped. It was then run there against `master` at `726ef41`:
  - `dockerd` starts when run as root.
  - The image layers come from `pkg-containers.githubusercontent.com`, so that host was added to the cloud environment's allowed hosts.
  - The session's TLS-intercepting proxy is not trusted inside the build, so the build used a sandbox-only copy of the `Dockerfile` that adds the proxy CA (`SSL_CERT_FILE`). The committed `Dockerfile` is unchanged and needs no change for builds outside that proxy.
  - `docker run --rm thucyd` (default `CMD pytest`): 21 passed on Python 3.12.13, thucyd 0.2.7.
- **Commits 2–8 have red pipelines (expected).** Until commit 9 the branch still ran the old conda CI, which runs the tests from the source tree without installing thucyd. From commit 2 on, `importlib.metadata.version("thucyd")` raises `PackageNotFoundError` there. Pipelines #26–#31 fail for that reason only; the new CI is green from commit 9 on ([#32](https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3223480329), [#33](https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3223483408), [#34](https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3223483960)).
- **Commit 1 also drops `[tool.bumpversion]`.** It pointed at `setup.py`, which commit 1 deletes; `uv version` replaces it.
- **Commit 6 (ruff format) is absent.** `ruff format` at 80 columns changed nothing, and the connector cannot make an empty commit.
- **Ruff per-file ignores (§6).** After the autofixes, 32 findings remained that would mean changing library behaviour or test data, so they are ignored by file instead, each with a comment in `pyproject.toml`: `B028` (FutureWarning without `stacklevel`) in `impl.py`; `E501`, `NPY002` (seeded legacy `np.random`) and `B017` (`assertRaises(Exception)`) in `tests/`. Revisit with the 1.0.0 changes.
- **Images: `trixie-slim`, not `bookworm-slim` (§7, §8).** uv no longer publishes `bookworm-slim` images for the pinned 0.11.32; CI and the `Dockerfile` use `ghcr.io/astral-sh/uv:0.11.32-python3.X-trixie-slim`.
- **Python 3.15 (§7).** NumPy 2.5.5 ships cp315 wheels, so `pytest-3.15` runs as `allow_failure`. There is no uv 3.15 image yet, so it runs a uv-managed 3.15 on the 3.14 image. It passes.
- **conda-forge recipe (§10).** Host and test pin `python {{ python_min }}` exactly and run takes `python >={{ python_min }}`, as conda-forge's convention requires (§10.4 says `>=` in host). `{% set python_min = "3.12" %}` is the meta.yaml form of the context entry. The build script uses `--no-build-isolation`. `sha256` is still the stale value, to be corrected at release time.
- **CI details (§7).** `UV_PYTHON` overrides `.python-version` in each matrix job, and `UV_PYTHON_DOWNLOADS=never` keeps each job on the image's interpreter. Coverage is 100% (branch coverage on).
- **Lock:** numpy 2.5.5, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.8 (uv 0.11.32).
- **Secret detection in MR pipelines (`99944e3`).** The first MR pipeline ([#36](https://gitlab.com/thucyd-dev/thucyd/-/pipelines/3223488615)) skipped `secret_detection`: the template runs it in MR pipelines only with `AST_ENABLE_MR_PIPELINES: "true"`, and the workflow rules run only MR pipelines once an MR is open. The variable is now set globally.
- **Plan ticked before the merge.** §13 F is ticked on the branch, because nothing is committed to `master` directly; the merge follows this commit.
