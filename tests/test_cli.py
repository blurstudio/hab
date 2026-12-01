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


def test_cli_multi_site_pathsep(config_root):
    """Test that multiple sites get combined with multiple paths in-order"""
    sites = [
        i
        for i in config_root.iterdir()
        if i.name.startswith("site") and i.suffix == ".json"
    ]
    assert len(sites) >= 5  # need at least 5 existing paths for testing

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
