# x402-guard

Python package for inspecting HTTPS 402 endpoints, validating allowed assets (USDC, USDT), and enforcing max USD spend limits.

## Installation

```bash
pip install x402-guard
```

Or install in development mode:

```bash
pip install -e .
```

## Usage

```python
from x402_guard.guard import X402Guard, PaymentPolicy

# Default policy: allows USDC and USDT, no spend limit
policy = PaymentPolicy()
guard = X402Guard(policy)

# Inspect a 402 endpoint
result = guard.inspect_endpoint(
    "https://example.com/402",
    amount_usd=10.50,
    asset="USDC"
)
print(result)
# {'url': 'https://example.com/402', 'asset': 'USDC', 'amount_usd': 10.5, 'tls_required': True, 'allowed': True}

# Custom policy with spend limit
policy = PaymentPolicy(max_usd_spend=100.0, allowed_assets=["USDC"])
guard = X402Guard(policy)
```

## Classes

### `PaymentPolicy`

Configuration for payment validation.

- `allowed_assets`: List of allowed asset symbols (default: `["USDC", "USDT"]`)
- `max_usd_spend`: Maximum USD spend allowed (default: `None`, no limit)
- `require_tls`: Whether TLS is required (default: `True`)

### `X402Guard`

Guard that inspects 402 endpoints and validates requests.

- `validate_asset(asset)`: Validate asset is allowed
- `validate_spend(amount_usd, asset)`: Validate spend is within limit
- `inspect_endpoint(url, amount_usd, asset)`: Full inspection and validation

### `SecurityViolationError`

Raised when a security violation is detected.

## License

MIT