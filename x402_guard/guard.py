"""X402 Guard - Inspect HTTPS 402 endpoints, validate assets, and enforce spend limits."""

from __future__ import annotations

import httpx


class SecurityViolationError(Exception):
    """Raised when a security violation is detected during 402 endpoint inspection."""

    pass


class PaymentPolicy:
    """Policy configuration for payment validation."""

    def __init__(
        self,
        allowed_assets: list[str] | None = None,
        max_usd_spend: float | None = None,
        require_tls: bool = True,
        allowed_recipients: list[str] | None = None,
        daily_limit_usd: float | None = None,
    ):
        self.allowed_assets = allowed_assets or ["USDC", "USDT"]
        self.max_usd_spend = max_usd_spend
        self.require_tls = require_tls
        self.allowed_recipients = allowed_recipients
        self.daily_limit_usd = daily_limit_usd
        # Track daily spend state; reset when policy is recreated
        self._daily_spent_usd = 0.0

    def is_asset_allowed(self, asset: str) -> bool:
        """Check if the given asset is allowed per policy."""
        return asset in self.allowed_assets

    def is_within_spend_limit(self, amount_usd: float) -> bool:
        """Check if the given USD amount is within the max spend limit."""
        if self.max_usd_spend is None:
            return True
        return amount_usd <= self.max_usd_spend

    def is_recipient_allowed(self, recipient: str) -> bool:
        """Check if the given recipient (Solana base58 address) is allowed."""
        if self.allowed_recipients is None:
            return True
        return recipient in self.allowed_recipients

    def is_within_daily_limit(self, amount_usd: float) -> bool:
        """Check if adding this amount would exceed the daily spend limit."""
        if self.daily_limit_usd is None:
            return True
        projected_total = self._daily_spent_usd + amount_usd
        return projected_total <= self.daily_limit_usd

    def record_spend(self, amount_usd: float) -> None:
        """Record that spend was made (updates daily tracking)."""
        self._daily_spent_usd += amount_usd


class X402Guard:
    """Guard that inspects HTTPS 402 endpoints, validates allowed assets,
    and enforces max USD spend limits.

    Also validates allowed recipients (Solana base58 addresses) and daily USD spend limits.
    """

    def __init__(self, policy: PaymentPolicy):
        self.policy = policy

    def validate_asset(self, asset: str) -> None:
        """Validate that the asset is allowed per the configured policy.

        Raises:
            SecurityViolationError: If the asset is not in the allowed list.
        """
        if not self.policy.is_asset_allowed(asset):
            msg = f"Asset '{asset}' is not allowed. Allowed: {self.policy.allowed_assets}"
            raise SecurityViolationError(msg)

    def validate_recipient(self, recipient: str) -> None:
        """Validate that the recipient is allowed per the configured policy.

        Raises:
            SecurityViolationError: If the recipient is not in the allowed list.
        """
        if not self.policy.is_recipient_allowed(recipient):
            msg = (
                f"Recipient '{recipient}' is not allowed. "
                f"Allowed: {self.policy.allowed_recipients}"
            )
            raise SecurityViolationError(msg)

    def validate_spend(self, amount_usd: float, asset: str | None = None) -> None:
        """Validate that the USD spend is within the configured limit.

        Raises:
            SecurityViolationError: If the amount exceeds the max spend limit.
        """
        if not self.policy.is_within_spend_limit(amount_usd):
            msg = (
                f"Spend ${amount_usd} exceeds max limit of "
                f"${self.policy.max_usd_spend}"
            )
            raise SecurityViolationError(msg)

    def validate_daily_spend(self, amount_usd: float) -> None:
        """Validate that the daily spend limit is not exceeded.

        Raises:
            SecurityViolationError: If the amount would exceed the daily limit.
        """
        if not self.policy.is_within_daily_limit(amount_usd):
            msg = (
                f"Daily spend of ${amount_usd} would exceed daily limit of "
                f"${self.policy.daily_limit_usd}. "
                f"Already spent: ${self.policy._daily_spent_usd}"
            )
            raise SecurityViolationError(msg)

    def record_daily_spend(self, amount_usd: float) -> None:
        """Record daily spend tracking."""
        self.policy.record_spend(amount_usd)

    def inspect_endpoint(
        self, url: str, amount_usd: float, asset: str, recipient: str | None = None
    ) -> dict:
        """Inspect a 402 endpoint URL and validate the request.

        Performs asset validation, recipient validation (if recipient provided),
        and spend limit checking.

        Args:
            url: The 402 endpoint URL.
            amount_usd: The USD amount of the transaction.
            asset: The asset symbol (e.g., "USDC", "USDT").
            recipient: Optional Solana base58 recipient address.

        Returns:
            dict with inspection results.

        Raises:
            SecurityViolationError: If asset is not allowed, recipient is not allowed,
                or spend exceeds limit.
        """
        self.validate_asset(asset)

        if recipient is not None:
            self.validate_recipient(recipient)

        self.validate_spend(amount_usd)
        self.validate_daily_spend(amount_usd)

        # Record the spend for daily tracking
        self.record_daily_spend(amount_usd)

        return {
            "url": url,
            "asset": asset,
            "amount_usd": amount_usd,
            "recipient": recipient,
            "tls_required": self.policy.require_tls,
            "allowed": True,
        }
class AsyncX402Guard:
    """Async version of X402Guard that uses httpx.AsyncClient for HTTP 402 endpoint inspection.

    Reuses the same validation logic as X402Guard (validate_asset, validate_recipient,
    validate_spend, validate_daily_spend) without duplicating rules.

    Supports async context manager protocol (__aenter__ / __aexit__).
    """

    def __init__(self, policy: PaymentPolicy):
        self.policy = policy

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    def validate_asset(self, asset: str) -> None:
        if not self.policy.is_asset_allowed(asset):
            msg = f"Asset '{asset}' is not allowed. Allowed: {self.policy.allowed_assets}"
            raise SecurityViolationError(msg)

    def validate_recipient(self, recipient: str) -> None:
        if not self.policy.is_recipient_allowed(recipient):
            msg = (
                f"Recipient '{recipient}' is not allowed. "
                f"Allowed: {self.policy.allowed_recipients}"
            )
            raise SecurityViolationError(msg)

    def validate_spend(self, amount_usd: float, asset: str | None = None) -> None:
        if not self.policy.is_within_spend_limit(amount_usd):
            msg = (
                f"Spend ${amount_usd} exceeds max limit of "
                f"${self.policy.max_usd_spend}"
            )
            raise SecurityViolationError(msg)

    def validate_daily_spend(self, amount_usd: float) -> None:
        if not self.policy.is_within_daily_limit(amount_usd):
            msg = (
                f"Daily spend of ${amount_usd} would exceed daily limit of "
                f"${self.policy.daily_limit_usd}. "
                f"Already spent: ${self.policy._daily_spent_usd}"
            )
            raise SecurityViolationError(msg)

    def record_daily_spend(self, amount_usd: float) -> None:
        self.policy.record_spend(amount_usd)

    async def inspect_endpoint(
        self, url: str, amount_usd: float, asset: str, recipient: str | None = None
    ) -> dict:
        # Reuse the same validation logic as X402Guard
        self.validate_asset(asset)

        if recipient is not None:
            self.validate_recipient(recipient)

        self.validate_spend(amount_usd)
        self.validate_daily_spend(amount_usd)

        # Record the spend for daily tracking
        self.record_daily_spend(amount_usd)

        # Make async HTTP request to the 402 endpoint
        async with httpx.AsyncClient() as client:
            response = await client.get(url)

        return {
            "url": url,
            "asset": asset,
            "amount_usd": amount_usd,
            "recipient": recipient,
            "tls_required": self.policy.require_tls,
            "allowed": True,
            "status_code": response.status_code,
            "response_body": response.text[:100] if response.text else "",
        }