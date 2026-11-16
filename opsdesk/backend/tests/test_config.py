from opsdesk.backend.app.core.config import settings


def test_tboh_validation():
    # Valid TBOH codes
    assert settings.validate_tboh("TBOH-100245") is True
    assert settings.validate_tboh("TBOH-999999") is True
    assert settings.validate_tboh("TBOH-000001") is True

    # Invalid TBOH codes
    assert settings.validate_tboh("TBOH-12345") is False
    assert settings.validate_tboh("TBOH-ABCDEF") is False
    assert settings.validate_tboh("INVALID") is False
    assert settings.validate_tboh("TBOH-1234567") is False


def test_taxonomy_completeness():
    assert len(settings.INTENTS) == 10
    assert "check_in_issue" in settings.INTENTS
    assert "inventory_sync" in settings.INTENTS
    assert len(settings.THEMES) == 8
    assert len(settings.PRIORITIES) == 4
    assert len(settings.STATUSES) == 6
    assert len(settings.ROLES) == 5
