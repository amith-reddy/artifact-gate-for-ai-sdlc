from baseline_app.app.notifications import NotificationAttempt, send_with_retry


def test_retries_transient_notification_errors() -> None:
    attempts = []

    def sender() -> None:
        attempts.append("send")
        if len(attempts) < 3:
            raise TimeoutError("transient")

    result = send_with_retry(sender, max_attempts=3, backoff_seconds=0)

    assert result.delivered is True
    assert len(result.attempts) == 3
    assert all(isinstance(item, NotificationAttempt) for item in result.attempts)


def test_stops_after_max_attempts() -> None:
    def sender() -> None:
        raise TimeoutError("still down")

    result = send_with_retry(sender, max_attempts=2, backoff_seconds=0)

    assert result.delivered is False
    assert len(result.attempts) == 2
    assert result.attempts[-1].error == "still down"
