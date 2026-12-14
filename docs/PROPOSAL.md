# Proposal: bounded recall, focused distillation and OKF

Status: proposal with a working prototype on this branch.

## How it works today

`sync/extract-session.py` reads the harness's JSONL log from disk and writes markdown
straight to a file. The model sees only a few status lines, so capture is cheap. The file
holds the dialogue and one-line tool annotations, not tool output or hidden reasoning.

Context cost appears in three other places:

1. `/pickup` tells the AI to read the most recent transcript, or two. That grows with every session.
2. `/wrap` has the AI create the session file, then the script rewrites it. In one Claude Code
   session the harness then re-injected the changed file, transcript included, into context.
3. `/explore` asks for verbatim quotes with surrounding context. This suits a reserve, not a quick question.

`/explore` and `/pulse` gather and reflect, but no skill answers one question briefly with
its sources. `explore` says so by design: "Depth over synthesis."

The notes have YAML frontmatter but no `type`, so they do not conform to
[Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md) 0.2.

## Changes

| Problem | Change |
|---|---|
| Transcript re-injected on write | Recap in `sessions/{name}.md`, transcript in `sessions/raw/{name}.md`, which only the script touches |
| Unbounded reads | `distill/kb.py`: `list`, `search` and `tail` with hard output caps; `/pickup` uses them |
| No focused distillation | `/distill`: one question, a note under 40 lines, each claim footnoted to a quoted source |
| Not OKF | `type` in new files, `add-type` for old ones, `check`, and `index` for progressive disclosure |
| `status: todo` collides with OKF's `draft / stable / deprecated` | Task docs use `task_status` |

Each of `sessions/`, `reserves/`, `tasks/` and `ai/` is its own OKF bundle, so no paths move.

## Moving existing notes

```bash
python3 .claude/skills/distill/kb.py add-type          # preview
python3 .claude/skills/distill/kb.py add-type --write
python3 .claude/skills/distill/kb.py check
```

Existing task docs need `status:` renamed to `task_status:` by hand.

## What this does not do

- Search is by keyword. It misses a discussion that used different words.
- Sampling a transcript loses some of the tone that reading all of it gives.
- `/explore` is unchanged.
- `check` reads frontmatter line by line and does not validate the YAML.
- `log.md` is not generated.
- The script has tests. The edited skill instructions have not been run by an agent.

## Possible next steps

- A `verified` step in `/wrap`, so a person can promote draft distillations.
- `stale_after` on distillations about things that change, flagged by `/pulse`.
- Optional semantic search, only if keyword misses turn out to matter.
