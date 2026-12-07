"""Pytest unit tests for x402_guard module."""

from x402_guard.guard import X402Guard, PaymentPolicy, SecurityViolationError


def test_default_policy_allows_usdc():
    """Default policy should allow USDC asset."""
    policy = PaymentPolicy()
    guard = X402Guard(policy)
    result = guard.inspect_endpoint("https://example.com/402", 10.0, "USDC")
    assert result["allowed"] is True


def test_default_policy_allows_usdt():
    """Default policy should allow USDT asset."""
    policy = PaymentPolicy()
    guard = X402Guard(policy)
    result = guard.inspect_endpoint("https://example.com/402", 10.0, "USDT")
    assert result["allowed"] is True


def test_default_policy_rejects_btc():
    """Default policy should reject BTC asset."""
    policy = PaymentPolicy()
    guard = X402Guard(policy)
    try:
        guard.validate_asset("BTC")
        assert False, "Expected SecurityViolationError"
    except SecurityViolationError:
        pass


def test_custom_policy_with_asset():
    """Custom policy should allow specified assets only."""
    policy = PaymentPolicy(allowed_assets=["USDC"])
    guard = X402Guard(policy)
    # USDC should be allowed
    result = guard.inspect_endpoint("https://example.com/402", 10.0, "USDC")
    assert result["allowed"] is True
    # USDT should be rejected
    try:
        guard.validate_asset("USDT")
        assert False, "Expected SecurityViolationError"
    except SecurityViolationError:
        pass


def test_spend_limit_within_bounds():
    """Spend within limit should pass."""
    policy = PaymentPolicy(max_usd_spend=100.0)
    guard = X402Guard(policy)
    result = guard.inspect_endpoint("https://example.com/402", 50.0, "USDC")
    assert result["allowed"] is True


def test_spend_limit_exceeds():
    """Spend exceeding limit should raise SecurityViolationError."""
    policy = PaymentPolicy(max_usd_spend=100.0)
    guard = X402Guard(policy)
    try:
        guard.inspect_endpoint("https://example.com/402", 200.0, "USDC")
        assert False, "Expected SecurityViolationError"
    except SecurityViolationError:
        pass


def test_no_spend_limit():
    """Policy with no max spend should allow any amount."""
    policy = PaymentPolicy(max_usd_spend=None)
    guard = X402Guard(policy)
    result = guard.inspect_endpoint("https://example.com/402", 999.0, "USDC")
    assert result["allowed"] is True


def test_inspect_endpoint_returns_dict():
    """inspect_endpoint should return a dict with expected keys."""
    policy = PaymentPolicy()
    guard = X402Guard(policy)
    result = guard.inspect_endpoint("https://example.com/402", 10.5, "USDC")
    assert isinstance(result, dict)
    assert result["url"] == "https://example.com/402"
    assert result["asset"] == "USDC"
    assert result["amount_usd"] == 10.5
    assert result["tls_required"] is True


def test_validate_asset_raises():
    """validate_asset should raise SecurityViolationError for disallowed asset."""
    policy = PaymentPolicy(allowed_assets=["USDC"])
    guard = X402Guard(policy)
    try:
        guard.validate_asset("ETH")
        assert False, "Expected SecurityViolationError"
    except SecurityViolationError:
        pass


def test_validate_spend_raises():
    """validate_spend should raise SecurityViolationError when over limit."""
    policy = PaymentPolicy(max_usd_spend=50.0)
    guard = X402Guard(policy)
    try:
        guard.validate_spend(100.0)
        assert False, "Expected SecurityViolationError"
    except SecurityViolationError:
        pass


def test_allowed_recipients_default_none():
    """Default policy should allow any recipient (None allowed_recipients)."""
    policy = PaymentPolicy()
    guard = X402Guard(policy)
    result = guard.inspect_endpoint(
        "https://example.com/402", 10.0, "USDC", "So11111111111111111111111111111111"
    )
    assert result["allowed"] is True


def test_allowed_recipients_explicit():
    """Policy with explicit allowed_recipients should only allow those."""
    policy = PaymentPolicy(
        allowed_assets=["USDC", "USDT"],
        allowed_recipients=["So11111111111111111111111111111111", "Aa22222222222222222222222222222222"]
    )
    guard = X402Guard(policy)
    # Allowed recipient should pass
    result = guard.inspect_endpoint(
        "https://example.com/402", 10.0, "USDC", "So11111111111111111111111111111111"
    )
    assert result["allowed"] is True
    # Disallowed recipient should raise
    try:
        guard.inspect_endpoint(
            "https://example.com/402", 10.0, "USDC", "Bb33333333333333333333333333333333"
        )
        assert False, "Expected SecurityViolationError"
    except SecurityViolationError:
        pass


def test_daily_limit_within_bounds():
    """Daily spend within limit should pass."""
    policy = PaymentPolicy(max_usd_spend=None, daily_limit_usd=100.0)
    guard = X402Guard(policy)
    # First spend within limit
    result = guard.inspect_endpoint("https://example.com/402", 50.0, "USDC", "So11111111111111111111111111111111")
    assert result["allowed"] is True
    # Second spend should still be within daily limit
    result = guard.inspect_endpoint("https://example.com/402", 30.0, "USDT", "So11111111111111111111111111111111")
    assert result["allowed"] is True


def test_daily_limit_exceeds():
    """Daily spend exceeding limit should raise SecurityViolationError."""
    policy = PaymentPolicy(max_usd_spend=None, daily_limit_usd=100.0)
    guard = X402Guard(policy)
    # First spend
    guard.inspect_endpoint("https://example.com/402", 60.0, "USDC", "So11111111111111111111111111111111")
    # Second spend would exceed daily limit
    try:
        guard.inspect_endpoint("https://example.com/402", 50.0, "USDT", "So11111111111111111111111111111111")
        assert False, "Expected SecurityViolationError"
    except SecurityViolationError:
        pass


def test_daily_limit_none():
    """Policy with no daily limit should allow any amount."""
    policy = PaymentPolicy(max_usd_spend=None, daily_limit_usd=None)
    guard = X402Guard(policy)
    result = guard.inspect_endpoint("https://example.com/402", 999.0, "USDC", "So11111111111111111111111111111111")
    assert result["allowed"] is True