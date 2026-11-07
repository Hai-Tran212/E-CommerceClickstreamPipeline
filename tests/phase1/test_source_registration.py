"""Registration is explicit; reruns cannot silently accept modified source bytes."""

import pytest

from scripts.phase1.register_sources import register_source


def test_explicit_registration_repeats_but_rejects_drift(tmp_path):
    source = tmp_path / "source.csv"
    source.write_bytes(b"id\n0001\n")
    manifest = tmp_path / "registration.json"
    register_source(source, manifest, "v1", "source.csv")
    original = manifest.read_bytes()
    register_source(source, manifest, "v1", "source.csv")
    assert manifest.read_bytes() == original
    source.write_bytes(b"id\n0002\n")
    with pytest.raises(ValueError, match="Registration differs"):
        register_source(source, manifest, "v1", "source.csv")
    assert manifest.read_bytes() == original
