from typing import List, Optional
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    For production, it's recommended to use a secrets management vault.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        protected_namespaces=()
    )
    
    # Application
    environment: str = Field(default="development", description="Environment: development, staging, production")
    log_level: str = Field(default="INFO", description="Logging level")
    app_name: str = Field(default="Trading System", description="Application name")

    # Security
    server_api_key: Optional[str] = Field(default=None, description="API key for securing server-to-server communication")
    
    # Database
    database_url: str = Field(default="postgresql://trading_user:trading_pass@timescaledb:5432/trading_db", description="PostgreSQL connection URL")
    db_pool_size: int = Field(default=10, description="Database connection pool size")
    db_max_overflow: int = Field(default=20, description="Max overflow connections")
    
    # Redis
    redis_url: str = Field(default="redis://redis:6379", description="Redis connection URL")
    redis_ttl: int = Field(default=3600, description="Default Redis TTL in seconds")
    
    # S3/MinIO
    s3_endpoint: str = Field(default="http://minio:9000", description="S3 endpoint")
    s3_access_key: str = Field(default="minioadmin", description="S3 access key")
    s3_secret_key: str = Field(default="minioadmin", description="S3 secret key")
    s3_bucket: str = Field(default="trading-artifacts", description="S3 bucket name")
    
    # Binance API
    binance_api_key: Optional[str] = Field(default=None, description="Binance API key")
    binance_api_secret: Optional[str] = Field(default=None, description="Binance API secret")
    binance_testnet: bool = Field(default=False, description="Use Binance testnet")
    
    # Alpaca API (Stocks)
    alpaca_api_key: Optional[str] = Field(default=None, description="Alpaca API key")
    alpaca_api_secret: Optional[str] = Field(default=None, description="Alpaca API secret")
    alpaca_base_url: str = Field(default="https://paper-api.alpaca.markets", description="Alpaca base URL")
    
    # News API
    news_api_key: Optional[str] = Field(default=None, description="NewsAPI key")
    
    # Social Media APIs
    twitter_bearer_token: Optional[str] = Field(default=None, description="Twitter/X bearer token")
    reddit_client_id: Optional[str] = Field(default=None, description="Reddit client ID")
    reddit_client_secret: Optional[str] = Field(default=None, description="Reddit client secret")
    
    # Email/SMTP
    smtp_host: str = Field(default="smtp.gmail.com", description="SMTP host")
    smtp_port: int = Field(default=587, description="SMTP port")
    smtp_user: Optional[str] = Field(default=None, description="SMTP username")
    smtp_password: Optional[str] = Field(default=None, description="SMTP password")
    smtp_from: str = Field(default="Trading System <noreply@trading.local>", description="From address")
    alert_email_to: Optional[str] = Field(default=None, description="Alert recipient email")
    
    # Model Configuration
    model_version: str = Field(default="v1.0.0", description="Model version")
    prediction_horizon: str = Field(default="5m", description="Prediction horizon: 1m, 5m, 1h, 1d")
    signal_threshold: float = Field(default=0.65, description="Signal probability threshold", ge=0.0, le=1.0)
    confidence_threshold: float = Field(default=0.70, description="Alert confidence threshold", ge=0.0, le=1.0)
    
    # Risk Management
    max_position_size: float = Field(default=0.1, description="Max position size as fraction", ge=0.0, le=1.0)
    stop_loss_pct: float = Field(default=0.02, description="Stop loss percentage", ge=0.0)
    take_profit_pct: float = Field(default=0.05, description="Take profit percentage", ge=0.0)
    max_drawdown: float = Field(default=0.15, description="Max drawdown circuit breaker", ge=0.0, le=1.0)
    
    # Trading Mode
    trading_enabled: bool = Field(default=False, description="Enable live trading (CRITICAL)")
    paper_trading: bool = Field(default=True, description="Paper trading mode")
    
    # Feature Flags
    enable_news_ingestion: bool = Field(default=False, description="Enable news ingestion")
    enable_social_ingestion: bool = Field(default=False, description="Enable social media ingestion")
    enable_stock_data: bool = Field(default=False, description="Enable stock data ingestion")
    
    # Performance
    ingestion_batch_size: int = Field(default=100, description="Batch size for ingestion")
    feature_computation_interval: int = Field(default=60, description="Feature computation interval (seconds)")
    prediction_interval: int = Field(default=60, description="Prediction interval (seconds)")
    max_workers: int = Field(default=4, description="Max concurrent workers")
    
    # Multi-Timeframe Configuration
    data_timeframes: List[str] = Field(default=["1m", "5m", "1h", "4h", "1d"], description="Timeframes to collect")
    micro_agent_timeframe: str = Field(default="5m", description="Timeframe for micro agent")
    macro_agent_timeframe: str = Field(default="4h", description="Timeframe for macro agent")
    
    # Backtesting
    backtest_start_date: str = Field(default="2024-05-01", description="Backtest start date")
    backtest_end_date: str = Field(default="2024-11-01", description="Backtest end date")
    backtest_initial_capital: float = Field(default=10000.0, description="Initial capital for backtesting")
    backtest_commission: float = Field(default=0.001, description="Commission rate")
    
    # Monitored Symbols
    crypto_symbols: List[str] = Field(
        default=[
            "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
            "ADAUSDT", "AVAXUSDT", "DOGEUSDT", "DOTUSDT", "MATICUSDT",
            "LINKUSDT", "SHIBUSDT", "LTCUSDT", "TRXUSDT", "ATOMUSDT",
            "UNIUSDT", "ETCUSDT", "XLMUSDT", "FILUSDT", "APTUSDT"
        ],
        description="Top 20 crypto symbols to monitor"
    )
    stock_symbols: List[str] = Field(
        default=["AAPL", "GOOGL", "MSFT", "TSLA", "NVDA"],
        description="Stock symbols to monitor"
    )
    
    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment.lower() == "development"

    @field_validator("prediction_horizon")
    def validate_horizon(cls, v: str) -> str:
        """Validate prediction horizon."""
        valid_horizons = ["1m", "5m", "15m", "1h", "4h", "1d"]
        if v not in valid_horizons:
            raise ValueError(f"Invalid horizon {v}. Must be one of {valid_horizons}")
        return v
    
    @model_validator(mode='after')
    def check_production_secrets(self) -> 'Settings':
        """Ensure critical secrets are set in production."""
        if self.is_production:
            critical_secrets = {
                "server_api_key": self.server_api_key,
                "binance_api_key": self.binance_api_key,
                "binance_api_secret": self.binance_api_secret,
            }
            for name, value in critical_secrets.items():
                if not value:
                    raise ValueError(f"CRITICAL: '{name}' secret must be set in production environment.")
        return self


# Create a module-level settings instance for easy imports across the app
settings = Settings()