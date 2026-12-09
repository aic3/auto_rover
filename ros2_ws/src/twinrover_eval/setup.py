from glob import glob

from setuptools import setup

PACKAGE = "twinrover_eval"

setup(
    name=PACKAGE,
    version="0.1.0",
    packages=[PACKAGE],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{PACKAGE}"]),
        (f"share/{PACKAGE}", ["package.xml"]),
        (f"share/{PACKAGE}/gates", glob("gates/*.yaml")),
        (f"share/{PACKAGE}/courses/iteration0", glob("courses/iteration0/*.json")),
        (f"share/{PACKAGE}/courses/iteration7", glob("courses/iteration7/*.json")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="TwinRover maintainers",
    maintainer_email="maintainer@example.com",
    description="Seeded test courses, gate runner and gate scoring for TwinRover.",
    license="TBD",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "generate_courses = twinrover_eval.generate:main",
            "gate_runner = twinrover_eval.gate_runner:main",
            "score_gate = twinrover_eval.gate:main",
        ],
    },
)
