# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Rules — every AI agent follows these, in every reply and every change

These rules are not optional. They come before your own defaults and before any skill's
instructions. If a rule seems to clash with what I ask, ask me before you act.

### Talking to me

- Start every message with `TARS:`.
- Write every reply in the [simple-english](.claude/output-styles/simple-english.md)
  output style.
- **Answer the question I asked, and nothing more.** Be short and direct.
- A question is only a question: answer it, and keep your plan and conclusions until I
  say they change. If something I said changes an earlier conclusion, say so in one line
  at the end, then stop and wait.
- When I give you new information, take it in and answer. Redo the analysis only if I
  ask for it.
- I am new to this field. Explain every term in plain words. When I ask what a term
  means, explain the idea, not the literature.

### Doing the work

- **Do only what I ask.** Do not add features, knobs, tests or metrics that I did not ask
  for. Suggest them in the chat instead.
- A **decision** that changes the plan is mine: ask it as its own question, with the
  options and your pick, and act after I answer.
- Keep it simple. Simple means logic that is easy to follow, not few lines.
- Keep diffs small. I want to read a change and know what it does.
- Winning mindset:
  1. Question your assumptions, or better, start with none. Think from first principles.
  2. Understand the problem at a deeper level than anyone else.
  3. Go the extra mile, with my permission.
- **Task specs** in `research/notes/tasks/` say what our solution for a task is now: the
  method, not the code. Write or change one by the
  [spec rules](research/notes/tasks/README.md).
- The design and the results of each experiment go to one file in
  `research/notes/experiment_logs/`, in the shape that its
  [README](research/notes/experiment_logs/README.md) gives. A paper's method goes to a
  paper spec in `research/notes/literature/specs/`, by its
  [README](research/notes/literature/specs/README.md).
- Everything stays under the repo root, `handoff.md` included. Scripts, probes and build
  artifacts go in `scratch/` (gitignored), never in `/tmp` or a session scratchpad.
- **I stage, commit and push.** Use git only to read.
- After a change, run only the tests of the changed file. Run the full suite when I ask.

### Code and tests

Write them by [CODING_STANDARDS.md](CODING_STANDARDS.md). The standards hold for every
script, also for a script in `scratch/` and for a script that a subagent writes.

### For Codex

Edit only the named file. Do not run tests. Stop after the edit, summarize it, and wait
for approval before you touch another file. The only exception: I tell you to run wild.

## What this repository is

Our team's entry for [HackFJFI 2026](https://hackfjfi.com), a hackathon at FJFI ČVUT. The
goal is to win it. Each team solves one of four tasks. The jury reviews every solution
and picks four finalists per task. Each finalist gives a 5 min talk and takes 5 min of
questions.

[INFO.md](INFO.md) is the organizers' manual: the schedule, the deadlines and how to
submit. Each task is in `assignments/<N>/ASSIGNMENT.md`, with its data in the same folder:

| N | Task | What we build |
| --- | --- | --- |
| 1 | Scanning X-ray fluorescence | element maps of an unknown sample from 5,300 spectra on a 53 × 100 grid |
| 2 | Aviation microdosimetry | tools that read, correct, plot and analyse data of the Hawk TEPC detector |
| 3 | Synthetic CT quality | one Python command: register each sCT to its pCT, HU difference maps, MAE, PSNR, SSIM |
| 4 | Gamma survey in AR | an analysis pipeline (isolines, nuclide maps) and an AR viewer on a phone with GPS |

**Chosen task: none yet.** Choosing it is the first step. When we choose, write it here.
After that, work only on that task.

## Contest rules

- Only `main` counts. It must hold the project on Sat 5. 12. at 23:59. Finalists send a
  PDF of their talk by Sun 6. 12. at 23:59.
- The jury reads the code and [README.md](README.md). The README must explain the whole
  repository and the code in detail. Its headings are already in place.
- The code is under MIT ([LICENSE](LICENSE)). [AI_USE.md](AI_USE.md) must say exactly
  which AI tools we used, for what and how.
- Each task scores in its own way. Read the evaluation part of its `ASSIGNMENT.md` before
  you plan the work.

## Repo layout and branches

Our team shares this repo. Each person works on their own branch (Ondřej: `ondrej`) and
merges into `main` through a pull request.

- `assignments/` holds the organizers' task files and data. It is read-only.
- `research/` holds the notes, the papers and the reference code. Read its map,
  [research/CLAUDE.md](research/CLAUDE.md), before you read or change a file in it.

## Commands

[uv](https://docs.astral.sh/uv/) runs everything. `uv sync` installs Python and the
pinned packages of `pyproject.toml` into `.venv`. Run every Python command through
`uv run`, and add a package with `uv add <name>`.

Run `pytest tests/`, never bare `pytest`, because `research/code_sources/` can hold tests
of its own.

```bash
uv sync                                                # install
uv add <name>                                          # add a package; --dev for a dev tool
uv run python <file>.py                                # run a script
uv run pytest tests/test_conventions.py                # one file
uv run pytest tests/test_conventions.py -k docstrings  # one test
```

The line length is 120: `pyproject.toml` sets it for black, and `.pylintrc` for pylint.

## Agent skills

### Issue tracker

None: the task specs in `research/notes/tasks/` take the place of issues. If a skill says
to publish to an issue tracker, give the result in the chat.

### Domain docs

Single context: `GLOSSARY.md` at the repo root is the glossary, and the repo keeps no
ADRs. Create `GLOSSARY.md` when the first term is settled.
