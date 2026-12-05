from src.legal_qa_service import should_follow_up


def test_follow_up_is_due_on_threshold_day() -> None:
    assert should_follow_up(days_since_delivery=7, follow_up_days=7)
    assert not should_follow_up(days_since_delivery=6, follow_up_days=7)

