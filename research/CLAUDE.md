# research/ — notes, papers and the reference code

- `notes/` — working notes. `solution.md` is the solution spec, and `spec_rules.md` says
  how to write it. `fixes.md` is the list of open work: the fixes of each task and the
  to-dos, sorted by importance. `experiment_logs/` holds
  the experiments, one file each. `literature/` holds the studies of the topics of
  our task. `learning/` holds explainers of the theory. Its `term_list.md` holds the
  words that we use, each with one meaning.
- `code_sources/` (GITIGNORED) — reference code, **not ours**. Treat every tree in it as
  a read-only reference unless the user says otherwise. **To run** one, read
  [reference_code.md](notes/reference_code.md).
- **Papers: grep the transcript, don't open the PDF.** Every PDF in `papers/` has a
  `pdftotext -layout` transcript as a sibling `.md`; open the PDF only for figures.
  [bibliography_index.md](papers/bibliography_index.md) is the entry point — a tracked
  table of paper → files → one-line summary. Add a row whenever a PDF is added, and
  generate its transcript with `pdftotext -layout <file>.pdf <file>.md`.
- The PDFs and their transcripts are gitignored. Of `papers/`, only
  `bibliography_index.md` is tracked.
