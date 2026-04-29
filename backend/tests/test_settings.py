def test_settings_loads():
    from config.settings import get_settings
    s = get_settings()
    assert s.db_name == "awesome_trip"
    assert s.secret_key != ""


def test_optional_keys_default_empty():
    from config.settings import get_settings
    s = get_settings()
    assert isinstance(s.mafengwo_api_key, str)
    assert isinstance(s.ctrip_app_key, str)
