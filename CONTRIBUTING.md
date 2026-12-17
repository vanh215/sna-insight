# Contributing

## Workflow

1. Pick a task from `docs/PHAN_CONG_DE21.md` (codes A1–A9, B1–B7).
2. Branch from `main`: `git switch -c feat/a3-brandes`.
3. Commit in small steps. Message format: `type(scope): summary`, for example
   `feat(centrality): add Brandes betweenness` or `test(graph): property test for degree`.
   Types: `feat`, `fix`, `test`, `docs`, `perf`, `refactor`, `ci`, `chore`.
4. Push and open a pull request. The other member reviews and merges it. Nobody merges their own PR.
5. Never commit directly to `main`.

## Rules from the course brief

- Core algorithms are written by us. Reference libraries (NetworkX, igraph, leidenalg) are for cross-checking only.
- Every proved invariant gets a property-based test (Hypothesis).
- Branch coverage of the core stays at or above 85%.
- Performance work: write the plain Python version first, profile, then add `@njit` to the hot function only. Record before and after timings in `experiments/`.
- Random generators use fixed seeds.
- Data: record source, licence and access date in `data/`. No personal data without consent.
- AI tools may be used for coding and drafting, but each use goes in `docs/AI_USAGE.md` (tool, purpose, affected content). We remain responsible for every proof, line of code and number.

## Local checks before pushing

```bash
ruff check .
mypy
pytest
```
