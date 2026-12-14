---
name: pr-review
description: Review a TwinRover pull request against this repo's rules (ROS 2 contract, robot profiles, parts registry, iteration gates, tests, writing style) and post the review on GitHub. Use when asked to review a PR, and on every PR we open, before it merges.
---

# Reviewing a TwinRover pull request

A review here answers one question: can this merge without breaking the rover, the sim, or the rules that keep them in step? Read the whole diff, check it against the list below, verify each finding, then post one review.

## 1. Gather the facts

Use `gh api` REST calls. GraphQL and `gh pr` don't work in cloud sessions.

```bash
gh api repos/aic3/auto_rover/pulls/N                      # title, body, head sha, mergeable state
gh api repos/aic3/auto_rover/pulls/N/files --paginate     # changed files and patches
gh api repos/aic3/auto_rover/commits/SHA/check-runs       # CI results for the head commit
gh api repos/aic3/auto_rover/pulls/N/ccr/review_threads   # existing review threads
```

Check out the head branch and read changed files in full, not only the patch. Many problems sit next to the changed lines.

## 2. Check it against the repo's rules

Go through every section that the diff touches. Skip the ones it doesn't.

**Correctness**
- Code does what the PR says. Trace edge cases: empty lists, missing keys, angle wraparound, units.
- Every import has a matching `exec_depend` or `test_depend` in `package.xml`. New files are installed (`CMakeLists.txt` `install()`, `setup.py` `data_files`).
- Launch files still take `profile:=` and use the profile's namespace. Nothing hard-codes a namespace or a frame prefix.

**ROS 2 contract** ([docs/ros2-contract.md](../../../docs/ros2-contract.md))
- Any new, renamed or retyped topic, frame, unit, service or action is in the contract, edited in the same PR.
- An additive change bumps the minor version. A breaking change bumps the major version and has an ADR.
- Sim and rover publish the same names and types. If only one side is updated, the PR says when the other follows.

**Robot profiles** ([ADR 0003](../../../docs/adr/0003-profiles-as-single-source-of-truth.md))
- Geometry, sensor poses and sensor parameters come from the profile. Flag any number copied into a URDF, config file, Unity script or firmware that the profile already holds.
- A new sensor type is in `KNOWN_SENSOR_TYPES` and has a `<type>_visual` macro.

**Safety chain**
- The order stays twist_mux, then the collision monitor, then the ESP32 watchdog. The e-stop lock stays at priority 255, and a learned policy stays the lowest-priority input.
- Voice never clears an e-stop. Nothing new bypasses the collision monitor.

**Printed parts** ([docs/parts.md](../../../docs/parts.md))
- New parts take the next free ID, and IDs are never reused. A change to fit or a joint bumps the revision letter, and both sides of the joint change together.

**Plans, gates and decisions**
- Iteration checklists in `docs/iterations.md` match what was actually done. Don't tick a box for half the work.
- Gate numbers say whether they're proposed or measured.
- A hard-to-reverse or cross-subsystem decision has an ADR.

**Tests and CI**
- New behavior has tests, and a bug fix has a test that would have caught it.
- No test is skipped, disabled or loosened just to get green.
- Generated files are current. For example, the committed courses must match `twinrover_eval.generate`.
- All seven CI jobs pass on the head commit: `prose`, `profiles-and-urdf`, `python-tests`, `cad`, `unity-core`, `firmware` and `ros2-build`.

**Docs and writing**
- CHANGELOG has an entry under "Unreleased". The package table in `ros2_ws/README.md` lists any new package.
- Text follows the writing style in CONTRIBUTING.md: US English, plain words, short full sentences. `tools/check_prose.py` catches spelling and filler, but you still read for tone.
- No secrets, tokens, personal emails or internal host names anywhere in the diff.

**Design: reuse, modularity and quality**

The repo owner weighs this as heavily as correctness. Read the PR as a design, not only as a diff.

- **Reuse.** Look for logic that already exists somewhere else in the repo, or that this PR writes twice: profile loading, YAML and JSON handling, frame and angle math, CLI boilerplate, launch-file helpers. Point at the existing function, or propose the shared one and where it should live.
- **Modularity.** Pure logic should be separate from ROS, Unity and firmware glue, so it can be tested without them and used again by later work. Ask whether the module and package boundaries fit the planned packages in `ros2_ws/README.md`, and whether the next iteration could build on this without a rewrite.
- **Quality.** Check names, error messages, dead code, hidden coupling between modules, and magic numbers that belong in a profile, a gate file or a config overlay.

**Platform optimizations**

Look for changes that make the platform cheaper or faster to run, now or in later iterations:

- **CI:** caching (apt, rosdep, pip), job layout, and work that two jobs both do.
- **Rover runtime on the Raspberry Pi 5:** CPU and memory use, Python vs C++ for hot paths, QoS settings, polling vs callbacks, composable nodes.
- **Sim and tests:** the slowest steps, and the algorithms behind them.
- **Later iterations:** anything that would make the next ones easier, such as a format or interface a planned package will need.

Measure before you claim. Time the slow step, or count the duplicated lines. Most of these findings are a `suggestion`: give the concrete change and the expected benefit. Use `issue` only when the cost is real harm, such as CI timing out or the Pi running out of CPU.

## 3. Verify before you report

Prove each finding: run the test, trace the code path, or build the failing input. Drop anything you can't show. Run checks in a separate worktree (`git worktree add`), never in a working tree someone else is using, and remove it afterwards. Run the repo's checks on the head commit yourself:

```bash
python3 tools/check_prose.py
(cd ros2_ws && PYTHONPATH=src/twinrover_description:src/twinrover_eval:src/twinrover_navigation:src/twinrover_fleet pytest -q src/twinrover_description/test src/twinrover_eval/test src/twinrover_navigation/test src/twinrover_fleet/test)
(cd ros2_ws/src/twinrover_description && PYTHONPATH=. python3 -m twinrover_description.profile --check profiles)
```

Label each finding with a [Conventional Comments](https://conventionalcomments.org) label, and number them F1, F2 and so on. The numbers stay fixed across re-reviews.

| Label | Use it for | Blocks the merge? |
| --- | --- | --- |
| `issue (blocking)` | A bug, a broken rule above, a failing check, or new behavior with no test | Yes |
| `issue (non-blocking)` | A real problem that's small or unlikely. Fix it in this PR unless there's a reason not to | No, but answer it |
| `suggestion` | A better way, with the reason | No |
| `question` | Something you couldn't settle from the code | No, but answer it |
| `nitpick` | Optional polish. Keep these few | No |
| `praise` | Something done well and worth keeping | No |

Block only on real harm. Don't hold a PR to perfection.

**Our own PRs.** Claude writes most PRs here, so whoever reviews must not be anchored on the author's reasoning. Run the review in a fresh agent and give it only the PR number and this skill. Be more adversarial than usual. Look hardest at claims the PR makes about testing and at anything it says is "not in this PR".

## 4. Post the review

Post one review with `event: COMMENT`. GitHub doesn't let an author approve or request changes on their own PR, and our PRs come from the owner's account, so the verdict goes in the body. Each finding that points at a line is an inline comment on that line. Everything else goes in the body.

```bash
gh api repos/aic3/auto_rover/pulls/N/reviews -X POST --input review.json
```

`review.json` holds `commit_id` (the head sha), `event: "COMMENT"`, `body`, and `comments`. Each comment has `path`, `line`, `side: "RIGHT"` and `body`. Start each comment body with a hidden marker such as `<!-- pr-review:F2 -->`, so a re-run can find it instead of posting a duplicate.

The verdict is one of:
- **Approve**: no findings that need action.
- **Approve with suggestions**: nothing blocks, but there are suggestions or non-blocking issues.
- **Approve pending: <what>**: ready once something outside the code is done, such as a CI job finishing.
- **Request changes**: at least one `issue (blocking)`.

Write the body like this, and leave out empty sections:

```markdown
## PR N review: <verdict>

Reviewed `BASE..HEAD` (full head sha) on YYYY-MM-DD. About <n> changed lines, not counting generated files.

<Summary in 3 to 6 sentences: what the PR does, how sound it is, and what has to happen before it merges.>

### Verification performed

| Check | Result |
| --- | --- |
| CI on the head commit | 4 of 4 jobs passed |
| pytest, profile check, prose check | passed locally |
| Unity, hardware | Not run: no sim or rover in this session |

### Findings

#### F1. issue (blocking): <short title>
- **Where:** `path:line`
- **Problem:** <what's wrong>
- **Impact:** <what breaks, and for whom>
- **Evidence:** <the command, output or trace that shows it>
- **Fix:** <what to change>

### Praise
- <one or two things worth keeping>

### Out of scope or pre-existing
- <problems you found that this PR didn't cause>

---
_Generated by [Claude Code](https://claude.ai/code)_
```

If the PR is over about 400 changed lines, not counting generated files, say so in the summary and suggest how a similar change could be split next time. Every comment and reply ends with the footer above.

## 5. Re-review after fixes

- Review the range from the last reviewed head to the new head, plus anything the new commits touch.
- Mark each earlier finding **resolved**, **partially resolved**, **unresolved** or **withdrawn**, in a "Re-review status" section at the top of a short follow-up review.
- Reply on each finding's thread with what changed and the commit. Resolve the thread when the finding is resolved or withdrawn:

```bash
gh api -X POST repos/aic3/auto_rover/pulls/N/ccr/comments/COMMENT_ID/resolve
```
