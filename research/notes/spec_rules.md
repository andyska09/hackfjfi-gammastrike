# Spec rules

The solution spec, [solution.md](solution.md), says what our solution is now: the method,
not the code.

- Describe the solution at the level of a paper's method section. Name no function,
  field, file or array.
- Say what the solution does. Do not say what it does not do, and do not set "X is"
  against "Y is not".
- Describe only what is built now. No reasons, no history, no plans, no open questions.
- Use tables, formulas and short lists. Use a paragraph only for the purpose at the top.
- Give each value once, with its unit.
- A table of values can end with a `source` column. A cell links to the paper or the
  study in `literature/` that the value comes from, or says `ours`. A cell with no known source stays empty.
- One word, one meaning. The [term list](learning/term_list.md) holds the words.
- Write it in the [simple-english](../../.claude/output-styles/simple-english.md) style.
- Write formulas in LaTeX: `$...$` inline, and a `$$` line before and after a block.
  Do not put `|` in math, because it breaks a table row. Write `\lVert x \rVert` and
  `\lvert x \rvert`.
- Check each line against the code when you write or change the spec.
