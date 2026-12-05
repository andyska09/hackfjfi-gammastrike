# CLAUDE.md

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
- We must win. So keep this mindset:
  1. Question your assumptions, or better, start with none. Think from first principles.
  2. Understand the problem at a deeper level than anyone else.
  3. Work like a team of leading experts in the field of the task: start from the raw
     data, use the methods and tools of that field, and prove each result with a check
     that is not us.
  4. Aim above the task text. What `ASSIGNMENT.md` asks for is the floor.
  5. Go the extra mile, with my permission.
- `research/notes/solution.md` says what our solution is now: the method, not the code.
  Write or change it by the [spec rules](research/notes/spec_rules.md).
- Everything stays under the repo root, `handoff.md` included. Code that a tool or our
  solution builds on goes in `hawk/` from the start. Throwaway probes and build artifacts go
  in `scratch/` (gitignored), not in `/tmp` or a session scratchpad.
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
goal is to win it.

[INFO.md](INFO.md) is the organizers' manual: the schedule, the deadlines and how to
submit. Each task is in `assignments/<N>/ASSIGNMENT.md`, with its data in the same folder.

**Chosen task: Task 2, Aviation Microdosimetry**
([assignments/2/ASSIGNMENT.md](assignments/2/ASSIGNMENT.md)). Work only on this task.
[task_choice.md](research/notes/literature/task_choice.md) says why we chose it and what
the first probes of its data found.

## Contest rules

- Only `main` counts. It must hold the project on Sat 5. 12. at 23:59. Finalists send a
  PDF of their talk by Sun 6. 12. at 23:59.
- The jury reads the code and [README.md](README.md). The README must explain the whole
  repository and the code in detail. Its headings are already in place.
- The code is under MIT ([LICENSE](LICENSE)). [AI_USE.md](AI_USE.md) must say exactly
  which AI tools we used, for what and how.
- `README.md` and `AI_USE.md` are placeholders until the last step of the project. I say
  when that step starts. Take the state of the repo from
  [solution.md](research/notes/solution.md) and [roadmap.md](research/notes/roadmap.md).
- Each task scores in its own way. Read the evaluation part of its `ASSIGNMENT.md` before
  you plan the work.

## Repo layout and branches

Our team shares this repo. Each person works on their own branch (Ondřej: `ondrej`) and
merges into `main` through a pull request.

```
assignments/   the organizers' tasks and data: input, read-only
hawk/          our code, in one folder, named after the detector
results/       what the code makes: figures, tables, maps
research/      notes, papers and reference code
scratch/       throwaway scripts and outputs (gitignored)
README.md      explains all of it
```

Read the map of `research/`,
[research/CLAUDE.md](research/CLAUDE.md), before you read or change a file in it. The
structure of `research/` can change to fit the task. If a part of it gets in the way of
the work, tell me.

## Commands

[uv](https://docs.astral.sh/uv/) runs everything. Run every Python command through
`uv run`, and add a package with `uv add <name>`.

Run `pytest tests/`, never bare `pytest`, because `research/code_sources/` can hold tests
of its own.

The line length is 120: `pyproject.toml` sets it for black, and `.pylintrc` for pylint.

## Agent skills

### Issue tracker

None. If a skill says to publish to an issue tracker, give the result in the chat.

### Domain docs

Single context, and the repo keeps no ADRs. The glossary is the
[term list](research/notes/learning/term_list.md). Add each settled term there. Never
create a `GLOSSARY.md`, even when a skill says so.
