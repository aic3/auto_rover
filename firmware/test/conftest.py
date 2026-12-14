"""Builds the firmware's host tools for the pytest files here.

    PYTHONPATH=ros2_ws/src/twinrover_base pytest -q firmware/test

Set FIRMWARE_HOST_BUILD to a build folder that CMake already built, as CI
does, to skip the build here.
"""

import os
import pathlib
import shutil
import subprocess

import pytest

HERE = pathlib.Path(__file__).resolve().parent


@pytest.fixture(scope="session")
def host_build(tmp_path_factory):
    built = os.environ.get("FIRMWARE_HOST_BUILD")
    if built:
        return pathlib.Path(built)
    if not shutil.which("cmake"):
        pytest.skip("cmake isn't installed, so the firmware's host tools can't be built")
    out = tmp_path_factory.mktemp("firmware-host")
    subprocess.run(["cmake", "-S", str(HERE), "-B", str(out)], check=True, capture_output=True)
    subprocess.run(["cmake", "--build", str(out)], check=True, capture_output=True)
    return out
