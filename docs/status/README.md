# Status reviews

We write a status review at the end of every stage. A stage is one pull request, from opened to merged. Each review says what the stage did, what changed since the previous review, and what's left on the roadmap. Read them newest first to catch up on the project.

The `status-review` skill in `.claude/skills/` has the steps. The review is committed on the PR branch once the code is reviewed, so it merges with the work it describes.

## File names

`NNNN-YYYY-MM-DD-<slug>.md`, numbered from 0001 in order. The date is the day the review is written, and the slug is a few words from the PR title.

## Format

```markdown
# Status review NNNN: <stage title>

- **Date:** YYYY-MM-DD
- **Stage:** <PR link>, <N> commits, <files> files, +<added> / -<removed> lines
- **Previous review:** <link>, or "none" for the first

## Accomplished

What the stage delivered, one bullet per piece of work. Say what each piece
does and how it was verified (tests, CI job, measured number).

## Changes since the previous review

What's different now from the last review: new or changed packages, tools,
CI, process and decisions (link ADRs). Then the review findings and how each
was handled.

<roadmap section from tools/roadmap_status.py, pasted as it is>

## Next up

The next two or three items, in the order we plan to do them, and what each needs.

## Risks and open questions

What isn't verified yet, what could slip, and decisions the owner still needs to make.
```

The roadmap section ends with the full checklist in a collapsed `<details>` block, with a `####` line for each section. The next review's `--previous` reads only that block to work out what changed, so don't edit it by hand.
