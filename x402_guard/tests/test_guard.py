"""Pytest unit tests for x402_guard module."""

from x402_guard.guard import X402Guard, PaymentPolicy, SecurityViolationError


def test_default_policy_allows_usdc():
    """Default policy should allow USDC asset."""
    policy = PaymentPolicy()
    guard = X402Guard(policy)
    result = guard.inspect_endpoint("https://example.com/402", 10.0, "USDC")
    assert result["allowed"] is True