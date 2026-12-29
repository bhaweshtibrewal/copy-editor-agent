# Applying fixes safely

`apply` is a dry run unless you pass `--write`. With `--write` the sweeper:

1. Reads the file and records a fingerprint (SHA-256) of what it read.
2. Builds the fixed text in memory and shows the diff.
3. Reads the file again just before writing. If the fingerprint changed (an editor, a sync tool or a person touched
   it), it writes nothing and asks you to scan again. This stops it from overwriting someone else's edit.
4. Saves the original next to it as `name.bak` (then `.bak2` and so on, never overwriting an older backup).
5. Writes, reads back and confirms the file holds exactly what it meant to write.

Never rewritten:

- Markdown files whose front matter `status:` says published, posted, live or sent.
- CSV rows whose status column says the same. Pass the column with `--status-col`.

For a spreadsheet or CMS, export to CSV, sweep, review the diff, then import only the changed rows. Anything already
public stays as it is: editing a live post changes what readers and search engines already saw.
