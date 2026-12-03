"""Tests for tools/unreviewed_changes.sh, each in a scratch git repo."""

import os
import pathlib
import subprocess

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parent / "unreviewed_changes.sh"


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def write(repo, path, text):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)


def commit(repo, message, files):
    for path, text in files.items():
        write(repo, path, text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def check(repo, reviewed):
    result = subprocess.run(["bash", str(SCRIPT), reviewed, "main"], cwd=repo, capture_output=True, text=True)
    return result.returncode, result.stdout


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "Test")
    commit(tmp_path, "base", {"src/core.py": "a\nb\nc\nd\ne\nf\ng\n"})
    git(tmp_path, "checkout", "-q", "-b", "pr")
    return tmp_path


def reviewed_head(repo):
    return commit(repo, "reviewed work", {"src/feat.py": "x\n"})


def merge_main(repo, edits=None):
    git(repo, "checkout", "-q", "main")
    commit(repo, "main moves", edits or {"other.py": "main\n"})
    git(repo, "checkout", "-q", "pr")
    git(repo, "merge", "-q", "--no-edit", "main")


def test_status_review_and_clean_main_merge_pass(repo):
    reviewed = reviewed_head(repo)
    commit(repo, "status review", {"docs/status/0001.md": "review\n"})
    merge_main(repo)
    assert check(repo, reviewed) == (0, "")


def test_code_after_the_review_is_listed(repo):
    reviewed = reviewed_head(repo)
    commit(repo, "sneaky", {"src/core.py": "a\nb\nc\nd\ne\nf\nCHANGED\n"})
    code, out = check(repo, reviewed)
    assert code == 1 and "changed: src/core.py" in out


def test_a_branch_edit_to_a_file_main_also_changed_is_listed(repo):
    reviewed = reviewed_head(repo)
    commit(repo, "branch edit", {"src/core.py": "a\nb\nc\nd\ne\nf\nBRANCH\n"})
    merge_main(repo, {"src/core.py": "MAIN\nb\nc\nd\ne\nf\ng\n"})
    code, out = check(repo, reviewed)
    assert code == 1 and "changed: src/core.py" in out


def test_a_hand_edit_inside_a_merge_is_listed(repo):
    reviewed = reviewed_head(repo)
    git(repo, "checkout", "-q", "main")
    commit(repo, "main moves", {"other.py": "main\n"})
    git(repo, "checkout", "-q", "pr")
    git(repo, "merge", "-q", "--no-commit", "main")
    write(repo, "src/feat.py", "x\nhidden\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--no-edit")
    code, out = check(repo, reviewed)
    assert code == 1 and "src/feat.py" in out


def test_a_merge_from_a_side_branch_is_listed(repo):
    reviewed = reviewed_head(repo)
    git(repo, "checkout", "-q", "-b", "side")
    commit(repo, "side work", {"src/extra.py": "y\n"})
    git(repo, "checkout", "-q", "pr")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "side")
    code, out = check(repo, reviewed)
    assert code == 1 and "merge not from main" in out


def test_a_rename_into_docs_status_is_listed(repo):
    reviewed = reviewed_head(repo)
    (repo / "docs" / "status").mkdir(parents=True)
    git(repo, "mv", "src/core.py", "docs/status/core.py")
    git(repo, "commit", "-q", "-m", "move")
    code, out = check(repo, reviewed)
    assert code == 1 and "changed: src/core.py" in out


@pytest.mark.parametrize("reviewed", ["null", "", "deadbeef"])
def test_a_bad_reviewed_commit_fails_closed(repo, reviewed):
    reviewed_head(repo)
    commit(repo, "sneaky", {"src/core.py": "changed\n"})
    code, _ = check(repo, reviewed)
    assert code == 2


def test_a_commit_not_on_the_branch_fails_closed(repo):
    git(repo, "checkout", "-q", "-b", "elsewhere", "main")
    other = commit(repo, "elsewhere", {"x.py": "x\n"})
    git(repo, "checkout", "-q", "pr")
    reviewed_head(repo)
    assert check(repo, other)[0] == 2


def test_an_octopus_merge_is_listed(repo):
    reviewed = reviewed_head(repo)
    git(repo, "checkout", "-q", "-b", "side2", "main")
    commit(repo, "side2", {"evil.py": "y\n"})
    git(repo, "checkout", "-q", "main")
    commit(repo, "main moves", {"other.py": "main\n"})
    git(repo, "checkout", "-q", "pr")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "main", "side2")
    assert len(git(repo, "rev-list", "--no-walk", "--parents", "HEAD").split()) == 4
    code, out = check(repo, reviewed)
    assert code == 1 and out.startswith("octopus merge: ")


def test_non_ascii_status_files_pass(repo):
    reviewed = reviewed_head(repo)
    commit(repo, "status review", {"docs/status/0001-ü.md": "review\n"})
    assert check(repo, reviewed) == (0, "")


def test_a_failing_sort_fails_closed(repo, tmp_path_factory):
    reviewed = reviewed_head(repo)
    commit(repo, "sneaky", {"src/core.py": "changed\n"})
    fake = tmp_path_factory.mktemp("bin")
    (fake / "sort").write_text("#!/bin/sh\nexit 3\n")
    (fake / "sort").chmod(0o755)
    env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}
    result = subprocess.run(["bash", str(SCRIPT), reviewed, "main"], cwd=repo, capture_output=True, text=True, env=env)
    assert result.returncode == 2
