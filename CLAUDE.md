# Working on TwinRover

Read [README.md](README.md) for what the project is and [CONTRIBUTING.md](CONTRIBUTING.md) for where things go.

## Writing

Follow the "Writing style" section of CONTRIBUTING.md for everything you write here: docs, ADRs, code and YAML comments, commit messages, PR descriptions, and issue and review text. In short:

- Use US English spelling (color, center, meter, gray, tire, modeled, randomize, analyze).
- Write like a person explaining to a teammate. Use full sentences in prose, keep them short, and say "we" for project decisions and "you" for instructions.
- Use plain words. Don't write "utilize", "leverage", "seamless", "in order to", "it's worth noting", or hype like "cutting-edge". <!-- prose-ok -->
- Be concrete: numbers with units, part IDs and file names, and say what's measured and what's proposed.
- Tables and checklists can stay terse, but avoid chains of semicolons.

When you edit existing text, bring the lines you touch up to this style. Don't rewrite unrelated sections.

## Pull requests

Every PR we open goes through the same loop, decided by the repo owner on 2026-12-03. You open it, review it with the `pr-review` skill, fix CI failures and answer comments, and merge it yourself once it's ready. Before the merge, write the stage's status review with the `status-review` skill (asked for by the owner on 2026-12-03). The `steward` skill has the details and the exact merge conditions. Stop and ask only when a comment asks for a larger change, when the owner asks you to hold a PR, or when you're blocked.

## Before you commit

```bash
python3 tools/check_prose.py
(cd ros2_ws && PYTHONPATH=src/twinrover_description:src/twinrover_eval:src/twinrover_navigation:src/twinrover_fleet:src/twinrover_base pytest -q src/twinrover_description/test src/twinrover_eval/test src/twinrover_navigation/test src/twinrover_fleet/test src/twinrover_base/test)
PYTHONPATH=tools pytest -q tools
cmake -S firmware/test -B /tmp/firmware-host && cmake --build /tmp/firmware-host && /tmp/firmware-host/firmware_tests
FIRMWARE_HOST_BUILD=/tmp/firmware-host PYTHONPATH=ros2_ws/src/twinrover_base:ros2_ws/src/twinrover_description pytest -q firmware/test
cd ros2_ws/src/twinrover_description && PYTHONPATH=. python3 -m twinrover_description.profile --check profiles
```

CI also renders the URDF for every profile and builds the firmware with ESP-IDF.
