# Lean 4 formalisation

`SnaInsight/PageRank.lean`: the PageRank update is an ℓ¹ contraction with factor α, and its fixed point is unique for α < 1.

```bash
cd lean
lake exe cache get   # prebuilt Mathlib, set MATHLIB_CACHE_DIR to choose where it is stored
lake build
```
