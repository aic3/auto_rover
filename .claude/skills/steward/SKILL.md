---
name: steward
description: Take a TwinRover pull request from opened to merged. Review it, fix CI failures, answer review comments, and merge it once it's ready. Use for every PR we open in this repo, and whenever a PR event (CI result, review, comment) arrives for one.
---

# Stewarding a TwinRover pull request

Every PR we open goes through the same loop until it merges. The repo owner decided this on 2026-12-03: Claude reviews each PR, follows up on CI and comments, and merges it once it's ready, without asking first. The owner can stop any PR at any time by saying so in chat or in a PR comment.

## Open it

1. Push the branch. CI also runs on branch pushes, so get it green before opening the PR if you can.
2. Open the PR against `main` with `gh api repos/aic3/auto_rover/pulls -X POST`. Fill in [the PR template](../../../.github/pull_request_template.md): "What and why" in a few plain sentences that link the issues, then every checklist line, ticked or explained. Write it in the project's writing style.
3. Subscribe to the PR's activity, so CI results, reviews and comments come to you.
4. Review it with the `pr-review` skill, in a fresh agent that sees only the PR number and the skill, and post the review.

## Work every open item

Each time you're woken on the PR, read it at its head commit and deal with everything open, in this order:

- **Merge conflict.** Merge `main` into the branch and push. Never rebase, amend or force-push a branch with a PR open.
- **Red CI.** Find the root cause from the job log (`gh api repos/aic3/auto_rover/actions/jobs/JOB_ID/logs`). Reproduce it locally when you can, fix it, and show the same check passing before you push. "Flaky" isn't a root cause. Re-run a job at most once. Never skip, disable or loosen a test to get green.
- **Review findings.** Fix every `issue (blocking)` and `issue (non-blocking)`, answer every `question`, and take the suggestions that are worth it. Reply on each thread either way, but leave review threads open: the re-review resolves each one once it has checked the fix. Then re-review the new commits with the `pr-review` skill.
- **Comments from people.** Do small asks, reply on the thread with what changed and the commit, and resolve the thread. If someone asks for a larger change, such as a redesign or a contract change, reply with a proposal and ask the owner in chat before doing it.
- **Bot comments.** Check the finding before acting on it. Fix what's real, and reply with what you traced when it isn't.

Batch nitpicks into the next push that's needed anyway. Don't push only for a nitpick.

## Write the status review

Once the findings are fixed and the re-review is done, write the stage's status review with the `status-review` skill. Commit it on the branch and push. It touches only `docs/status/`, so it needs a passing CI run but no new code review. If anything else changes after the last reviewed commit, re-review that change first.

## Merge when it's ready

Merge it yourself once all of these hold:

- The branch has a status review for this stage, and nothing changed after the last reviewed commit except `docs/status/` and clean merges from `main`. Find the reviewed commit and run the check:

  ```bash
  HEAD_SHA=$(gh api repos/aic3/auto_rover/pulls/N --jq .head.sha)
  REVIEWED=$(gh api repos/aic3/auto_rover/pulls/N/reviews --paginate \
    --jq '[.[] | select(.body | test("^## PR [0-9]+ (re-)?review"))] | last | .commit_id')
  git fetch origin main "pull/N/head" &&
    git checkout -q --detach "$HEAD_SHA" &&
    test "$(git rev-parse HEAD)" = "$HEAD_SHA" &&
    tools/unreviewed_changes.sh "$REVIEWED"
  ```

  The chain stops at the first failure, so a failed fetch or checkout can't run the check on an old checkout. Only exit 0 passes. Read `HEAD_SHA` once and use it for every condition below and for the merge, so a push that lands while you check can't slip through.

  Every reply on a review thread is also a review in that API, with the head commit at the time of the reply as its `commit_id`, so filter on the `pr-review` heading as above. The script must exit 0. It exits 1 and prints each unreviewed change if there is one: a file outside `docs/status/` (renames included), a merge that isn't from `main`, an octopus merge, or a hand edit inside a merge. Re-review those first. It exits 2 if `REVIEWED` isn't a commit on the branch, for example `null` when no review matched, or if git fails.
- Each of the seven CI jobs, `prose`, `profiles-and-urdf`, `python-tests`, `cad`, `unity-core`, `firmware` and `ros2-build`, has a run with conclusion `success` on the head commit (`gh api repos/aic3/auto_rover/commits/HEAD_SHA/check-runs`). A `skipped` run doesn't count: the `pull_request` run skips its jobs for our own branches, because the `push` run covers that commit.
- The branch contains the current `main` (`gh api repos/aic3/auto_rover/compare/main...HEAD_SHA` shows `behind_by` 0). Push runs test the branch head, not the merge, so if `main` moved, merge it into the branch and wait for CI again.
- GitHub reports no conflict (`mergeable_state` is `clean`). GitHub works this out in the background, so if it reads `unstable` while all seven jobs show `success`, ask again after a minute before you treat it as a block.
- The latest review's verdict is Approve or Approve with suggestions, no `issue` finding is unresolved, and every review thread is answered.
- No one asked in chat or on the PR to hold it.

Merge with a merge commit, pinned to the head you checked:

```bash
gh api repos/aic3/auto_rover/pulls/N/merge -X PUT \
  -f merge_method=merge -f sha=HEAD_SHA -f commit_title="<PR title> (#N)"
```

Then unsubscribe from the PR. Tell the owner what merged, using the status review: what the stage did, what's next, any risks, and a link to the review file on `main`.

## When you're stuck

If something blocks you that you can't fix, such as missing access, a decision only the owner can make, or a failure that isn't this PR's, say so once in chat. Name the blocker and what you need. Then wait for the next event instead of repeating it.
