"""Migration 61→62: a customized SOUL.md loses the old seed's narration ban and nothing else."""

from hermes_cli.config import migrate_config
from hermes_cli.default_soul import _NO_NARRATION_SOUL


def test_ban_leaves_every_customized_soul_and_the_rest_is_kept_byte_for_byte(tmp_path, monkeypatch):
    worker = tmp_path / "profiles" / "worker"
    worker.mkdir(parents=True)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    for home in (tmp_path, worker):
        (home / "config.yaml").write_text("_config_version: 61\n", encoding="utf-8")
    mine = "\r\nFale sempre em português.\r\n"
    (tmp_path / "SOUL.md").write_bytes((_NO_NARRATION_SOUL + mine).encode())
    (worker / "SOUL.md").write_bytes(b"\xef\xbb\xbfBe terse, no narrating tool calls\nthe user can see. Bye.\n")

    migrate_config(interactive=False, quiet=True)

    expected = _NO_NARRATION_SOUL.replace(", no narrating tool calls the user can see", "") + mine
    assert "narrating" not in expected
    assert (tmp_path / "SOUL.md").read_bytes() == expected.encode()
    assert (worker / "SOUL.md").read_bytes() == b"\xef\xbb\xbfBe terse. Bye.\n"
