import os
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from hab.cli import SharedSettings, _cli
from hab.parsers import Config


def test_site_paths_pathsep():
    """Each site path value may contain multiple paths separated by os.pathsep."""
    settings = SharedSettings(
        site_paths=[f"a.json{os.pathsep}b.json{os.pathsep}", "c.json"]
    )
    assert settings.site_paths == [
        Path(name).resolve() for name in ("a.json", "b.json", "c.json")
    ]


def test_cli_site_pathsep(config_root):
    """Click passes a pathsep joined --site value through without mangling it."""
    override = config_root / "site_override.json"
    main = config_root / "site_main.json"
    result = CliRunner().invoke(
        _cli, ["--site", f"{override}{os.pathsep}{main}", "dump", "--type", "site"]
    )
    assert result.exit_code == 0, result.output
    # The dump lists the resolved site files in the order they were passed
    output = result.output
    assert output.index(str(override.resolve())) < output.index(str(main.resolve()))


def test_cli_multi_site_pathsep(config_root):
    """Test that multiple sites get combined with multiple paths in-order"""
    site_names = [
        "site_env.json",
        "site_env_direct.json",
        "site_main.json",
        "site_os_specific.json",
        "site_override.json",
    ]
    sites = [config_root / n for n in site_names]
    assert all(s.exists() for s in sites), "Test site files are missing"

    # fmt: off
    result = CliRunner().invoke(
        _cli, [
            "--site", os.pathsep.join(map(str, sites[0:2])),
            "--site", str(sites[2]),
            "--site", os.pathsep.join(map(str, sites[2:])),
            "dump", "--type", "site",
        ]
    )
    # fmt: on

    assert result.exit_code == 0, result.output
    output = result.output

    # Get the position of each path printed to the output
    # Those indexes should be in order
    indexes = [output.index(str(p.resolve())) for p in sites]
    assert indexes == sorted(indexes)


DEVNULL_STDIO = {
    "stdin": subprocess.DEVNULL,
    "stdout": subprocess.DEVNULL,
    "stderr": subprocess.DEVNULL,
}


@pytest.mark.parametrize(
    "exe,blocking,stdio",
    (
        # Console python waits, and the alias inherits the host shell's streams.
        ("python.exe", True, {"stdout": None, "stderr": None}),
        # pythonw and habw exit right away, so a pipe would be left with no reader.
        ("pythonw.exe", False, DEVNULL_STDIO),
        ("habw.exe", False, DEVNULL_STDIO),
    ),
)
def test_cli_launch_stdio(monkeypatch, habcached_site_file, exe, blocking, stdio):
    """`hab launch` without --script-dir only gives a non-blocking alias DEVNULL."""
    calls = []

    class Proc:
        returncode = 0

    def launch(self, alias_name, args=None, blocking=False, **kwargs):
        calls.append((alias_name, blocking, kwargs))
        return Proc()

    monkeypatch.setattr(Config, "launch", launch)
    monkeypatch.setattr(sys, "executable", str(Path(sys.executable).with_name(exe)))

    result = CliRunner().invoke(
        _cli,
        ["--site", str(habcached_site_file), "launch", "app/aliased/mod", "global"],
    )
    assert result.exit_code == 0, result.output
    assert calls == [("global", blocking, stdio)]
