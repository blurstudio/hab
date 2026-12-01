import os
from pathlib import Path

from click.testing import CliRunner

from hab.cli import SharedSettings, _cli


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
