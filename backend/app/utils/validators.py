"""Input validators."""

def validate_symbol(symbol: str) -> bool:
    """Validate trading symbol format."""
    return len(symbol) >= 3 and symbol.isalnum()