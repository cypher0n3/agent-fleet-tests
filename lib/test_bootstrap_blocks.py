"""Tests of the generated entry bootstrap blocks, their generator, and the bootstrap code itself.

Cites R-LIB-002 (each tool finds its library from its own location and reports a missing library as
lib_missing with exit 13) and R-LIB-006 (the gate regenerates the blocks and fails when one differs).
"""

import importlib.util
import io
import runpy
import sys
from pathlib import Path

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import bootstrap_blocks as blocks

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "agent-fleet-lib" / "scripts" / "sync_bootstrap.py"
ASSET = ROOT / "agent-fleet-lib" / "assets" / "entry_bootstrap.py"
SOURCE = "def _x():\n    pass\n"

pytest_plugins = ["tests.lib.steps.g04"]


@scenario("lib/repository_and_gate.feature", "A tool whose library skill is missing prints a YAML error and exits 13")
def test_a_tool_without_its_library_prints_a_yaml_error_and_exits_13():
    """Bind the scenario to its steps."""


@scenario("lib/repository_and_gate.feature",
          "A tool finds its library through the resolved path when the unresolved path has none")
def test_a_tool_finds_its_library_through_the_resolved_path():
    """Bind the scenario to its steps."""


def run_main(*argv, **kwargs):
    """Run the command line; return the exit status and what it printed."""
    out = io.StringIO()
    return blocks.main(list(argv), out, **kwargs), out.getvalue()


@pytest.fixture(name="skills")
def skills_fixture(tmp_path):
    """A skills folder with one current tool, one stale tool, one tool with no block, and files that are no tools."""
    for skill in ("agent-fleet-lib", "herdr", "work-log"):
        (tmp_path / skill / "scripts").mkdir(parents=True)
        (tmp_path / skill / "SKILL.md").write_text("skill")
    (tmp_path / "notes.txt").write_text("not a skill folder")
    scripts = tmp_path / "herdr" / "scripts", tmp_path / "work-log" / "scripts"
    (scripts[0] / "good.py").write_text(f"{blocks.render_block(blocks.source_text())}\nmain()\n")
    (scripts[1] / "stale.py").write_text(f"{blocks.BEGIN}\nold\n{blocks.END}\nmain()\n")
    (scripts[1] / "bare.py").write_text("main()\n")
    (scripts[1] / "_private.py").write_text("x = 1\n")
    (tmp_path / "agent-fleet-lib" / "scripts" / "own.py").write_text("x = 1\n")
    (tmp_path / "tests" / "scripts").mkdir(parents=True)
    (tmp_path / "tests" / "scripts" / "no_skill_folder.py").write_text("x = 1\n")
    return tmp_path


def test_render_and_sync_replace_only_the_block():
    """The block is rendered between the markers without the docstring, and syncing twice changes nothing."""
    block = blocks.render_block(SOURCE)
    assert block.startswith(blocks.BEGIN + "\n") and block.endswith(blocks.END + "\n")
    text = f"import x\n\n{blocks.BEGIN}\nold\n{blocks.END}\n\nrest\n"
    synced = blocks.sync_text(text, SOURCE)
    assert synced == f"import x\n\n{block}\nrest\n"
    assert blocks.sync_text(synced, SOURCE) == synced
    assert "R-LIB-002" not in blocks.render_block(blocks.source_text())


def test_a_source_that_opens_a_docstring_it_never_closes_is_refused():
    """R-LIB-002: render_block fails loudly instead of writing a block from a broken source."""
    with pytest.raises(ValueError, match="never closes"):
        blocks.render_block('"""unclosed\nmain()\n')


def test_a_block_at_the_end_of_a_file_without_a_newline_and_missing_markers():
    """A block with no trailing newline is replaced; no marker pair, or END before BEGIN, gives None."""
    assert blocks.sync_text(f"{blocks.BEGIN}\nold\n{blocks.END}", SOURCE) == blocks.render_block(SOURCE)
    assert blocks.sync_text("plain\n", SOURCE) is None
    assert blocks.sync_text(f"{blocks.END}\n{blocks.BEGIN}\n", SOURCE) is None


def test_the_source_is_the_asset_file():
    """The source copy is the asset, and its docstring stays out of the rendered block."""
    assert blocks.source_text() == ASSET.read_text(encoding="utf-8")
    assert "sys.path.insert(0," in blocks.source_text()


def test_tools_exclude_the_library_and_private_files(skills):
    """A tool is a top-level script of a skill folder (with SKILL.md) other than the library, and not private."""
    names = [path.name for path in blocks.tool_files(skills)]
    assert names == ["good.py", "bare.py", "stale.py"]


def test_check_fails_when_a_generated_block_differs(skills):
    """--check exits 1, names the stale tool and the tool with no block, and changes nothing."""
    stale = skills / "work-log" / "scripts" / "stale.py"
    before = stale.read_text()
    status, out = run_main("--check", str(skills))
    assert status == 1
    assert out == (f'checked: 3\nstale:\n  - "{stale}"\n'
                   f'missing_block:\n  - "{skills / "work-log" / "scripts" / "bare.py"}"\n')
    assert stale.read_text() == before


def test_rewrite_fixes_stale_blocks_and_leaves_tools_with_no_block(skills):
    """Without --check a stale block is rewritten; a tool with no block stays as it is and exits 1."""
    status, _ = run_main(str(skills))
    assert status == 1
    stale = skills / "work-log" / "scripts" / "stale.py"
    assert stale.read_text() == f"{blocks.render_block(blocks.source_text())}main()\n"
    assert (skills / "work-log" / "scripts" / "bare.py").read_text() == "main()\n"
    assert blocks.run_sync(skills, check_only=True).stale == []


def test_every_tool_current_exits_0(skills):
    """With a block in every tool and none stale, both modes exit 0 and list nothing."""
    (skills / "work-log" / "scripts" / "stale.py").unlink()
    (skills / "work-log" / "scripts" / "bare.py").unlink()
    assert run_main("--check", str(skills)) == (0, "checked: 1\nstale: []\nmissing_block: []\n")
    assert not run_main(str(skills))[0]


def test_the_default_root_is_the_repository_checkout(skills):
    """With no folder named, the checkout holding the library is checked; here a stand-in folder is given."""
    for path in (skills / "work-log" / "scripts").glob("*.py"):
        path.unlink()
    assert not run_main("--check", default_root=skills)[0]


def test_the_real_repository_is_in_sync():
    """The tools of this checkout carry the current block."""
    assert not run_main("--check")[0]


@pytest.mark.parametrize("argv", [("--bogus",), ("a", "b"), ("--check", "--check")])
def test_usage_errors_exit_2_with_a_yaml_record(argv):
    """An unknown switch, a repeated switch, or two folders is a usage error shown as a YAML record."""
    status, out = run_main(*argv)
    assert status == 2
    assert out.startswith("error:\n  code: usage_error\n")
    assert "  usage: \"sync_bootstrap.py [--check] [SKILLS_ROOT]\"\n" in out


def test_a_missing_or_non_directory_folder_is_a_usage_error(tmp_path):
    """A folder that does not exist, or is a file, gives the usage record and exit 2, not a traceback."""
    (tmp_path / "file.txt").write_text("x")
    for target in (tmp_path / "absent", tmp_path / "file.txt"):
        status, out = run_main(str(target))
        assert status == 2
        assert out.startswith("error:\n  code: usage_error\n")


def test_the_script_runs_as_main(skills, monkeypatch, capsys):
    """Run as a program the script exits with the status of main; imported it does nothing."""
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--check", str(skills)])
    with pytest.raises(SystemExit) as caught:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert caught.value.code == 1
    assert "stale:" in capsys.readouterr().out
    runpy.run_path(str(SCRIPT), run_name="not_main")


def run_bootstrap(tool, monkeypatch):
    """Run the bootstrap source through `tool`, a link to it; return the module path the run leaves."""
    monkeypatch.setattr(sys, "path", list(sys.path))
    tool.parent.mkdir(parents=True, exist_ok=True)
    tool.symlink_to(ASSET)
    runpy.run_path(str(tool))
    return sys.path


def test_the_bootstrap_puts_the_library_scripts_first(tmp_path, monkeypatch):
    """With the library beside the tool's skill, its scripts folder becomes the first module path entry."""
    (tmp_path / "agent-fleet-lib").mkdir()
    (tmp_path / "agent-fleet-lib" / "SKILL.md").write_text("skill")
    path = run_bootstrap(tmp_path / "herdr" / "scripts" / "tool.py", monkeypatch)
    assert path[0] == str(tmp_path / "agent-fleet-lib" / "scripts")


def test_the_bootstrap_without_the_library_exits_13_with_the_record(monkeypatch, capsys):
    """With no library the bootstrap prints its own record and exits 13.

    The asset itself runs, so its lines count, with the lookup finding no SKILL.md.
    """
    monkeypatch.setattr(sys, "path", list(sys.path))
    real_is_file = Path.is_file
    # Faked because the asset always sits beside the real library, so no real path can make the lookup find none.
    monkeypatch.setattr(Path, "is_file", lambda self: self.name != "SKILL.md" and real_is_file(self))
    with pytest.raises(SystemExit) as caught:
        runpy.run_path(str(ASSET))
    assert caught.value.code == 13
    out = capsys.readouterr().out
    assert out.splitlines()[:2] == ["error:", "  code: lib_missing"]
    assert "agent-fleet-lib" in out and "dotagents" in out and "retryable: false" in out
    assert "Error" not in out


def test_the_markers_equal_the_ones_of_the_duplicate_code_plugin():
    """The pylint plugin skips the block between the same two marker lines this generator writes."""
    spec = importlib.util.spec_from_file_location("pylint_skip_bootstrap", ROOT / "tools" / "pylint_skip_bootstrap.py")
    plugin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plugin)
    assert (plugin.BEGIN, plugin.END) == (blocks.BEGIN, blocks.END)
    assert blocks.render_block(SOURCE).splitlines()[0] == plugin.BEGIN
    assert plugin.blank_generated_block(blocks.render_block(SOURCE).splitlines()) == [""] * 4


def test_a_skill_folder_without_scripts_has_no_tools(tmp_path):
    """A skill folder that holds a SKILL.md but no scripts folder adds no tool."""
    (tmp_path / "herdr").mkdir()
    (tmp_path / "herdr" / "SKILL.md").write_text("skill")
    assert not blocks.tool_files(tmp_path)
