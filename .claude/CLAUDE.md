# thucyd

Reference library for advanced eigenanalysis, published as `thucyd` on PyPI (primary) and
conda-forge (secondary). See the two papers cited in the README for the theory.

## Active work

Issue #12 grooms the docstrings and type hints, then releases 0.3.0 to TestPyPI. The plan and its
progress checklist are in `docs/development/docstrings-and-release-plan.md` on branch
`feature/issue-12.01`. Resume from the first unticked item in §10 of the plan.

## Package Structure

- `src/thucyd/eigen/` — `orient_eigenvectors`, `generate_oriented_eigenvectors` and their
  implementation (`impl.py`)
- `tests/` — mirrors `src/`

## Conventions

- **No conda** anywhere in the dev, test or CI path. Dependencies come from uv and `uv.lock`.
- Python >= 3.12.
- `pyproject.toml` lists dependencies by name only, one per line with a comment to the right.
  Versions come from `uv lock`; a constraint is added only when the code needs it, with a
  comment saying why.
- Lint and format: ruff, line length 80.
- Tests are native pytest: module-level `test_*` functions, plain asserts,
  `@pytest.mark.parametrize` with readable ids (`dim=5`) instead of loops, `pytest.raises` /
  `pytest.warns`. No `unittest`. Arrays compare with `np.testing`; seeded inputs use the legacy
  `np.random.seed` so the test data stays fixed.
- Executable scripts have no file extension (`scripts/make-venv`). The shebang identifies the
  language.
- The dev venv lives outside the repo at `~/venvs/venv-thucyd`, symlinked in as `venv`. All
  checkouts share that one venv.
- Stay conda-forge compatible: pure Python (`noarch`), runtime dependencies available on
  conda-forge, uv dev-only.

## Git

- Work happens on branches named `feature/issue-NNN.MM`: `NNN` is the issue number and `MM` is a
  two-digit sequence for successive branches on the same issue (`01`, `02`, …).
- Changes reach `master` only through an MR.
- Every commit message begins with the issue number: `issue #NNN: description`.
