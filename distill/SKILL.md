---
name: distill
description: Answer one focused question from your saved notes and transcripts without loading them into context, and keep the answer as a short, sourced note. Use when asked "what did we decide about X", "boil down what we know about X", or before reworking something discussed earlier.
argument-hint: [question]
---

# /distill - A short, sourced answer from a long history

`/explore` fills the tank: broad, verbatim, never compressed. `/distill` is the other
half: one question, one short answer, every claim traceable to where it was said.

Run the commands from your project folder.

---

## What to do

1. **Pin the question.** One sentence. If it is really two, run it twice.
2. **Search, don't read.** Pick the words the discussion would have used:
   ```bash
   python3 .claude/skills/distill/kb.py search checkpoint handoff
   ```
   The output is capped (4,000 characters by default). Refine the words rather than
   raising the cap. Never `cat` or Read a file under `sessions/raw/`.
3. **Too broad for one budget?** Hand it to a sub-agent with the question and the
   command above, and ask for the note in step 4 and nothing else. Its reading stays
   out of your context.
4. **Write the note** to `reserves/distilled/{slug}.md`:
   ```markdown
   ---
   type: Distillation
   title: {the question}
   description: {the answer in one sentence}
   generated: { by: {harness}/{model}, at: {YYYY-MM-DDThh:mm:ssZ} }
   status: draft
   sources:
     - id: s1
       resource: ../../sessions/raw/{file}.md
   ---

   # Answer
   Two to five sentences. Each claim carries a footnote.[^s1]

   # Still open
   What the sources do not settle.

   [^s1]: line {n}: "{a short verbatim quote}"
   ```
5. **Check it.** Every claim has a quote that actually says it. Drop any that does not.
   Keep the whole note under 40 lines.

`status: draft` stays until a person confirms the note. Then set `status: stable` and
add `verified: { by: human:{id}, at: {time} }`. An AI does not add `verified` for a human.

If the search finds nothing, say so. An absent answer is a result; do not fill it from
general knowledge.
