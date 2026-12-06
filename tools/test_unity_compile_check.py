"""The Unity compile check must mirror the package's asmdefs.

unity/Packages/com.twinrover.sim/Tests/CompileCheck~ builds each Unity
assembly in Runtime as its own dotnet project, so a reference an asmdef
lacks fails there as it would in Unity. That only holds while each project
lists the same references as its asmdef. This test checks that without
dotnet: every asmdef that uses the engine has a project, its references
match, and no project is left over from a removed asmdef.
"""

import json
import pathlib
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "unity" / "Packages" / "com.twinrover.sim"
ENGINE = "UnityEngine"     # every engine assembly gets the stubs, and asmdefs don't list it
SUPPORT = {"UnityEngine", "Connector"}    # folders of stand-ins, not package assemblies


def asmdefs(package):
    """Map assembly name to (folder name, references) for each asmdef that uses the engine.

    Also returns the problems with asmdefs the check can't vouch for. An
    asmdef anywhere but Runtime/<folder>/ would compile inside another
    project, with that project's references, or not at all. Engine-free code
    goes in the one asmdef in Runtime/Core, which Tests/Core~ builds. An
    .asmref is a problem too, because the check builds each folder with its
    own asmdef and doesn't follow it.
    """
    runtime = package / "Runtime"
    found, misplaced = {}, []
    for path in sorted(runtime.rglob("*.asmdef")):
        data = json.loads(path.read_text(encoding="utf-8"))
        where = path.relative_to(package)
        if data.get("noEngineReferences"):
            if path.parent != runtime / "Core":
                misplaced.append(f"{where}: engine-free code goes in the asmdef in Runtime/Core, which Tests/Core~ builds")
        elif path.parent.parent != runtime:
            misplaced.append(f"{where}: the compile check takes one asmdef per Runtime/<folder>")
        else:
            found[data["name"]] = (path.parent.name, set(data.get("references", [])))
    # An .asmref puts its folder in another assembly in Unity, but here the
    # folder would still compile with the project around it.
    for path in sorted(runtime.rglob("*.asmref")):
        misplaced.append(f"{path.relative_to(package)}: the compile check doesn't follow .asmref files, so give this code its own asmdef in Runtime/<folder>")
    return found, misplaced


def project(path):
    """(compile globs, referenced project names) of a csproj."""
    tree = ET.parse(path)
    compiles = [e.get("Include") for e in tree.iter("Compile")]
    refs = {pathlib.PurePosixPath(e.get("Include")).stem for e in tree.iter("ProjectReference")}
    return compiles, refs


def problems(package):
    check = package / "Tests" / "CompileCheck~"
    expected, found = asmdefs(package)
    for name, (folder, refs) in expected.items():
        csproj = check / folder / f"{name}.csproj"
        if not csproj.exists():
            found.append(f"{name}: no {csproj.relative_to(package)}")
            continue
        compiles, project_refs = project(csproj)
        if compiles != [f"$(Package)/Runtime/{folder}/**/*.cs"]:
            found.append(f"{name}: compiles {compiles}, expected Runtime/{folder}/**/*.cs only")
        if ENGINE not in project_refs:
            found.append(f"{name}: doesn't reference the {ENGINE} stubs")
        if project_refs - {ENGINE} != refs:
            found.append(f"{name}: references {sorted(project_refs - {ENGINE})}, but its asmdef lists {sorted(refs)}")
    for csproj in sorted(check.glob("*/*.csproj")):
        if csproj.parent.name not in SUPPORT and csproj.stem not in expected:
            found.append(f"{csproj.relative_to(package)} has no asmdef in Runtime")
    return found


def test_compile_check_mirrors_the_asmdefs():
    assert problems(PACKAGE) == []


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def csproj(folder, refs):
    items = "".join(f'<ProjectReference Include="{r}" />' for r in refs)
    return (f'<Project><ItemGroup><Compile Include="$(Package)/Runtime/{folder}/**/*.cs" />'
            f"{items}</ItemGroup></Project>")


def test_a_reference_missing_from_the_project_is_found(tmp_path):
    write(tmp_path / "Runtime/Core/A.Core.asmdef", '{"name": "A.Core", "noEngineReferences": true}')
    write(tmp_path / "Runtime/Robot/A.Robot.asmdef", '{"name": "A.Robot", "references": ["A.Core", "Other"]}')
    write(tmp_path / "Tests/CompileCheck~/Robot/A.Robot.csproj",
          csproj("Robot", ["../UnityEngine/UnityEngine.csproj", "../../Core~/A.Core.csproj"]))
    assert problems(tmp_path) == ["A.Robot: references ['A.Core'], but its asmdef lists ['A.Core', 'Other']"]


def test_a_missing_or_stale_project_is_found(tmp_path):
    write(tmp_path / "Runtime/World/A.World.asmdef", '{"name": "A.World"}')
    write(tmp_path / "Tests/CompileCheck~/Old/A.Old.csproj", csproj("Old", []))
    assert problems(tmp_path) == [
        "A.World: no Tests/CompileCheck~/World/A.World.csproj",
        "Tests/CompileCheck~/Old/A.Old.csproj has no asmdef in Runtime",
    ]


def test_a_misplaced_asmdef_is_found(tmp_path):
    engine_free = '{"name": "X", "noEngineReferences": true}'
    write(tmp_path / "Runtime/Core/A.Core.asmdef", engine_free)            # the one place for engine-free code
    write(tmp_path / "Runtime/Core/Deep/A.Core.Deep.asmdef", engine_free)  # Core~ would build it with Core's references
    write(tmp_path / "Runtime/Math/A.Math.asmdef", engine_free)            # nothing would build it
    write(tmp_path / "Runtime/Robot/Pure/A.Robot.Pure.asmdef", engine_free)  # built with the engine and Robot's references
    write(tmp_path / "Runtime/Robot/A.Robot.asmdef", '{"name": "A.Robot"}')
    write(tmp_path / "Runtime/Robot/Inner/A.Robot.Inner.asmdef", '{"name": "A.Robot.Inner"}')
    write(tmp_path / "Runtime/A.Top.asmdef", '{"name": "A.Top"}')
    write(tmp_path / "Runtime/Robot/Shared/Core.asmref", '{"reference": "A.Core"}')  # Core in Unity, Robot here
    write(tmp_path / "Tests/CompileCheck~/Robot/A.Robot.csproj",
          csproj("Robot", ["../UnityEngine/UnityEngine.csproj"]))
    engine_free_problem = ": engine-free code goes in the asmdef in Runtime/Core, which Tests/Core~ builds"
    assert problems(tmp_path) == [
        "Runtime/A.Top.asmdef: the compile check takes one asmdef per Runtime/<folder>",
        "Runtime/Core/Deep/A.Core.Deep.asmdef" + engine_free_problem,
        "Runtime/Math/A.Math.asmdef" + engine_free_problem,
        "Runtime/Robot/Inner/A.Robot.Inner.asmdef: the compile check takes one asmdef per Runtime/<folder>",
        "Runtime/Robot/Pure/A.Robot.Pure.asmdef" + engine_free_problem,
        "Runtime/Robot/Shared/Core.asmref: the compile check doesn't follow .asmref files, "
        "so give this code its own asmdef in Runtime/<folder>",
    ]


def test_a_matching_project_passes(tmp_path):
    write(tmp_path / "Runtime/World/A.World.asmdef", '{"name": "A.World", "references": ["A.Core"]}')
    write(tmp_path / "Tests/CompileCheck~/World/A.World.csproj",
          csproj("World", ["../UnityEngine/UnityEngine.csproj", "../../Core~/A.Core.csproj"]))
    assert problems(tmp_path) == []
