# Rules file format

The sweeper ships a starter list of stock AI phrasing. Add your own house list with `--rules my-rules.txt`, or use only
yours with `--only-rules`.

```text
# comments start with a hash
utilize => use            # a fix: applied by `apply --write`
in order to => to
it goes without saying => # an empty fix deletes the phrase
synergy                   # flag only: a person rewrites the sentence
re:\bvery (?:unique|perfect)\b   # a regular expression, flag only
```

- Matching ignores case. A fix keeps the first letter's case: "Utilize" becomes "Use".
- Plain phrases match whole words only, so "delve" does not match "delver".
- Prefer flag-only rules for anything where the right rewrite depends on the sentence. Automatic fixes are for
  one-for-one swaps that are always safe.
- Keep each house list short and specific to your voice. A list of hundreds of words flags good writing too.
