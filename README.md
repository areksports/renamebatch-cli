# renamebatch-cli

Small stdlib-only utility for renaming a directory of files with a numbered prefix. It previews every source-to-target pair first, then applies the plan only when `--apply` is present.

## Behavior

- Scans regular files in one directory; hidden files are skipped unless `--include-hidden` is set.
- Sorts by filename, case-insensitively, before numbering.
- Preserves each file's extension and pads the number with `--width` (default 4).
- Refuses to run when a target already exists; no file is renamed in that case.
- Records applied renames in an optional SQLite journal with `--journal`.
- Rolls back renames already performed if a later rename fails.

## Usage

    renamebatch photos/ --prefix trip- --start 1

Sample preview:

    beach.jpg -> trip-0001.jpg
    harbor.png -> trip-0002.png
    2 file(s) planned.
    Preview only. Re-run with --apply to rename.

Apply the same plan:

    renamebatch photos/ --prefix trip- --start 1 --apply --journal renames.sqlite

Useful options:

- `--start N` sets the first number.
- `--width N` sets zero padding, from 1 to 12.
- `--include-hidden` includes dotfiles.
- `--journal PATH` stores source, target, and timestamp rows in SQLite.

## Caveats

- Only files directly inside the given directory are considered; subdirectories are ignored.
- The tool does not preserve arbitrary metadata beyond what `Path.rename` keeps on the platform.
- Existing targets are treated as conflicts rather than overwritten.
- The prefix cannot contain path separators.

## Tests

    python -m unittest discover -s tests
