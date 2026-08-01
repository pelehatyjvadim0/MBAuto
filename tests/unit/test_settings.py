import json

from mbauto.infrastructure.settings import load_settings, save_settings


def test_saved_settings_live_in_configured_user_data_directory(monkeypatch, tmp_path):
    repository = tmp_path / "repository"
    data_directory = tmp_path / "user-data"
    repository.mkdir()
    monkeypatch.chdir(repository)
    monkeypatch.setenv("MBAUTO_DATA_DIR", str(data_directory))

    save_settings({"ai_provider": "openai", "ai_model": "gpt-demo"})

    assert json.loads((data_directory / "settings.json").read_text(encoding="utf-8")) == {
        "ai_model": "gpt-demo",
        "ai_provider": "openai",
    }
    assert load_settings() == {"ai_model": "gpt-demo", "ai_provider": "openai"}
    assert not (repository / "settings.json").exists()
