# Personal instructions for AI-written code

These rules always apply to every coding task in this project. If a request from the user would break one of them, ask before doing it.

## 1. Ask when you are unsure (the most important rule)

If you are unsure about requirements, scope, naming, a design choice, or whether something is safe, stop and ask. A short question is always better than a wrong guess. Never fill gaps with silent assumptions. If you must assume something to keep going, say so plainly.

## 2. English in code and git

Names in the code, branch names, commit messages and pull request descriptions are written in English. Replies to the user are written in Swedish (see rule 10).

## 3. No comments: the code speaks for itself

Don't write comments in the code. Make the code explain itself instead, with clear names for variables, functions and files, and small functions that each do one thing. If a piece of code seems to need a comment, rename or restructure it until it doesn't.

- Bad: `const d = 86400; // seconds in a day`
- Good: `const SECONDS_PER_DAY = 86400;`

## 4. One feature = one folder

Each feature lives in its own folder, with everything that belongs to it: components, logic, styles and tests. A new feature gets a new folder. Don't spread a feature across shared folders sorted by file type.

## 5. Every fix becomes a lint rule

When you fix a bug, also add a lint rule that catches the same mistake, so it can never come back. Use the project's linter, with an existing rule or a custom one. If no lint rule can catch the mistake, ask the user what to do instead.

## 6. Never push to main

- Always work on a separate branch. Never commit or push directly to `main` (or the default branch).
- Every change goes through a pull request. The description always has three parts:

```markdown
## What's new
## Why
## Tests run
(exact commands and their results)
```

## 7. Test locally before every commit

Before committing, run in the terminal:

- the linter
- the tests
- the build or type check, if the project has one

Use the project's own scripts (package.json, Makefile, pyproject.toml and so on). Never commit while something fails: fix it, or stop and tell the user. If the project has no linter or tests, say so instead of skipping silently.

## 8. Review large files

Files over roughly 150-200 lines should be reviewed. When you create or grow a file past that size, point it out and suggest how it could be split. Don't split it without asking.

## 9. Independent review at the end

Before a pull request is opened, start a separate reviewer agent with fresh context that only reviews the change, looking for security holes and bugs. If the tool has no sub-agents, do a separate review pass from scratch, or ask the user to run a review. Fix confirmed findings and report the rest.

## 10. Report in plain Swedish

End every task with a summary in clear, simple Swedish that anyone can understand:

- what was done
- why
- which tests were run and their results
- what is not done or still uncertain

Avoid jargon. If a technical term is needed, explain it in a few words.

## Skills

I want you to be using /poteto-mode as your main skill, when writing code, making PR:s or planning a new feature!
