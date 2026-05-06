from app.manifest import Manifest


def test_manifest_upsert_and_remove(tmp_path):
    manifest = Manifest(tmp_path / "manifest.sqlite3")

    manifest.upsert("policy.md", "abc", 1.0, 20, 3)
    assert manifest.count() == 1
    assert manifest.all()["policy.md"]["sha256"] == "abc"

    manifest.upsert("policy.md", "def", 2.0, 30, 4)
    assert manifest.count() == 1
    assert manifest.all()["policy.md"]["chunk_count"] == 4

    manifest.remove("policy.md")
    assert manifest.count() == 0

