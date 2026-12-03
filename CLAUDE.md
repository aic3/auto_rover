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

## Before you commit

```bash
python3 tools/check_prose.py
(cd ros2_ws && PYTHONPATH=src/twinrover_description:src/twinrover_eval pytest -q src/twinrover_description/test src/twinrover_eval/test)
cd ros2_ws/src/twinrover_description && PYTHONPATH=. python3 -m twinrover_description.profile --check profiles
```

CI also renders the URDF for every profile.
