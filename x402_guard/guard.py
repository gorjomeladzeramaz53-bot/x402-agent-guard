"""X402 Guard - Inspect HTTPS 402 endpoints, validate assets, and enforce spend limits."""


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
    ):
        self.allowed_assets = allowed_assets or ["USDC", "USDT"]
        self.max_usd_spend = max_usd_spend
        self.require_tls = require_tls

    def is_asset_allowed(self, asset: str) -> bool:
        """Check if the given asset is allowed per policy."""
        return asset in self.allowed_assets

    def is_within_spend_limit(self, amount_usd: float) -> bool:
        """Check if the given USD amount is within the max spend limit."""
        if self.max_usd_spend is None:
            return True
        return amount_usd <= self.max_usd_spend


class X402Guard:
    """Guard that inspects HTTPS 402 endpoints, validates allowed assets,
    and enforces max USD spend limits."""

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

    def inspect_endpoint(self, url: str, amount_usd: float, asset: str) -> dict:
        """Inspect a 402 endpoint URL and validate the request.

        Performs asset validation and spend limit checking.

        Returns:
            dict with inspection results.

        Raises:
            SecurityViolationError: If asset is not allowed or spend exceeds limit.
        """
        self.validate_asset(asset)
        self.validate_spend(amount_usd, asset)

        return {
            "url": url,
            "asset": asset,
            "amount_usd": amount_usd,
            "tls_required": self.policy.require_tls,
            "allowed": True,
        }