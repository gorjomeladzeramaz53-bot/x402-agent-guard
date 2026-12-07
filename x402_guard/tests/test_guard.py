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