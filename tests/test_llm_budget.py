"""Daily AI spending caps: a shop-wide USD budget and a per-person chat limit (managers exempt)."""
import pytest

from src.engine import llm_usage


@pytest.fixture(autouse=True)
def usage_db(tmp_path, monkeypatch):
    monkeypatch.setenv('LLM_USAGE_DB', str(tmp_path / 'usage.db'))
    monkeypatch.delenv('LLM_DAILY_BUDGET_USD', raising=False)
    monkeypatch.delenv('LLM_CHAT_PER_USER_DAY', raising=False)
    llm_usage._READY.clear()


def test_budget_trips_once_the_days_cost_reaches_the_cap(monkeypatch):
    monkeypatch.setenv('LLM_DAILY_BUDGET_USD', '1.0')
    assert not llm_usage.budget_exceeded()
    llm_usage.record('chat', 'gemini-3.5-flash', 500_000, 50_000)      # 0.75 + 0.45 = 1.20 USD
    assert llm_usage.spent_today_usd() == pytest.approx(1.2)
    assert llm_usage.budget_exceeded()


def test_a_zero_budget_means_no_cap(monkeypatch):
    monkeypatch.setenv('LLM_DAILY_BUDGET_USD', '0')
    llm_usage.record('chat', 'gemini-3.5-flash', 5_000_000, 500_000)
    assert not llm_usage.budget_exceeded()


def test_staff_are_limited_per_day_but_managers_are_not(monkeypatch):
    monkeypatch.setenv('LLM_CHAT_PER_USER_DAY', '3')
    assert [llm_usage.take_chat_quota('nv1', 'STAFF_OFFICIAL') for _ in range(3)] == [None, None, None]
    assert 'giới hạn' in llm_usage.take_chat_quota('nv1', 'STAFF_OFFICIAL')
    assert llm_usage.take_chat_quota('nv2', 'STAFF_OFFICIAL') is None      # another person is unaffected
    assert all(llm_usage.take_chat_quota('ql', 'MANAGER') is None for _ in range(10))


def test_over_budget_stops_chat_for_everyone_including_managers(monkeypatch):
    monkeypatch.setenv('LLM_DAILY_BUDGET_USD', '0.5')
    llm_usage.record('chat', 'gemini-3.5-flash', 1_000_000, 0)
    assert llm_usage.take_chat_quota('ql', 'MANAGER') == llm_usage.BUDGET_MESSAGE


def test_photo_reading_falls_back_to_manual_entry_when_over_budget(monkeypatch):
    from src.agent.config import AgentSettings
    from src.engine.vision_ocr import extract_image
    monkeypatch.setenv('LLM_DAILY_BUDGET_USD', '0.5')
    llm_usage.record('ocr', 'gemini-3.5-flash', 1_000_000, 0)
    from PIL import Image
    import io
    buf = io.BytesIO()
    Image.new('RGB', (200, 200), 'white').save(buf, 'PNG')
    cfg = AgentSettings(llm_enabled=True, allow_external_transfer=True, provider='gemini', model='gemini-3.5-flash')
    result = extract_image(image_bytes=buf.getvalue(), settings=cfg)
    assert result['status'] == 'OCR_DISABLED'
    assert 'nhập tay' in result['message']
