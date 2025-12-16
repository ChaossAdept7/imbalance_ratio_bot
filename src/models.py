from datetime import datetime
from typing import List, Tuple
from pydantic import BaseModel, Field
from enum import Enum


class TradingSymbol(str, Enum):
    """Supported trading symbols for monitoring."""
    BTC_USDT = "BTCUSDT"
    DOT_USDT = "DOTUSDT" 
    SOL_USDT = "SOLUSDT"


class OrderBookData(BaseModel):
    """Order book data from Binance WebSocket."""
    symbol: str = Field(..., description="Trading symbol (e.g., BTCUSDT)")
    bids: List[Tuple[str, str]] = Field(..., description="List of bid price-volume pairs")
    asks: List[Tuple[str, str]] = Field(..., description="List of ask price-volume pairs")
    timestamp: datetime = Field(default_factory=datetime.now, description="Data timestamp")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ImbalanceResult(BaseModel):
    """Result of imbalance ratio calculation."""
    symbol: str = Field(..., description="Trading symbol")
    ratio: float = Field(..., description="Imbalance ratio (-1 to 1)")
    bid_volume: float = Field(..., description="Total bid volume")
    ask_volume: float = Field(..., description="Total ask volume")
    timestamp: datetime = Field(default_factory=datetime.now, description="Calculation timestamp")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }