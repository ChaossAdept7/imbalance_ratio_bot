import asyncio
import json
import logging
from typing import List, AsyncGenerator, Optional
from datetime import datetime
import websockets
from websockets.exceptions import ConnectionClosed, WebSocketException
from .models import OrderBookData, TradingSymbol

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BinanceClient:
    """Async WebSocket client for Binance order book data streams."""
    
    def __init__(self, symbols: List[str], depth_limit: int = 10):
        """
        Initialize Binance WebSocket client.
        
        Args:
            symbols: List of trading symbols to monitor (e.g., ["BTCUSDT", "DOTUSDT"])
            depth_limit: Number of order book levels to request (default: 10)
        """
        self.symbols = [symbol.lower() for symbol in symbols]
        self.depth_limit = depth_limit
        self.base_url = "wss://stream.binance.com:9443"
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.reconnect_delay = 1.0  # Initial delay for exponential backoff
        self.max_reconnect_delay = 60.0  # Maximum delay between reconnection attempts
        self.is_running = False
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.disconnect()
    
    async def connect(self) -> None:
        """Establish WebSocket connection to Binance."""
        stream_names = [f"{symbol}@depth{self.depth_limit}" for symbol in self.symbols]
        
        if len(self.symbols) == 1:
            # Single stream format
            url = f"{self.base_url}/ws/{stream_names[0]}"
        else:
            # Combined streams format
            stream_path = "/".join(stream_names)
            url = f"{self.base_url}/stream?streams={stream_path}"
        
        try:
            logger.info(f"Connecting to Binance WebSocket: {url}")
            self.websocket = await websockets.connect(url)
            self.is_running = True
            self.reconnect_delay = 1.0  # Reset delay on successful connection
            logger.info("Successfully connected to Binance WebSocket")
        except Exception as e:
            logger.error(f"Failed to connect to Binance WebSocket: {e}")
            raise
    
    async def disconnect(self) -> None:
        """Close WebSocket connection."""
        self.is_running = False
        if self.websocket:
            try:
                await self.websocket.close()
                logger.info("Disconnected from Binance WebSocket")
            except Exception as e:
                logger.error(f"Error during disconnect: {e}")
            finally:
                self.websocket = None
    
    async def _reconnect_with_backoff(self) -> None:
        """Reconnect with exponential backoff."""
        logger.warning(f"Reconnecting in {self.reconnect_delay} seconds...")
        await asyncio.sleep(self.reconnect_delay)
        
        # Exponential backoff with jitter
        self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)
        
        try:
            await self.connect()
        except Exception as e:
            logger.error(f"Reconnection failed: {e}")
    
    def _parse_depth_message(self, message: dict) -> Optional[OrderBookData]:
        """
        Parse Binance depth stream message into OrderBookData model.
        
        Args:
            message: Raw WebSocket message from Binance
            
        Returns:
            OrderBookData instance or None if parsing fails
        """
        try:
            # Handle both single stream and combined stream formats
            if "stream" in message:
                # Combined streams format: {"stream": "btcusdt@depth10", "data": {...}}
                stream = message.get("stream", "")
                if "@depth" not in stream:
                    return None
                symbol = stream.split("@")[0].upper()
                data = message.get("data", {})
            else:
                # Single stream format: direct data without "stream" wrapper
                # The message itself contains the depth data
                if "bids" not in message or "asks" not in message:
                    return None
                # For single stream, we need to get symbol from the client's symbols list
                # Since we only have one symbol in single stream mode
                if len(self.symbols) == 1:
                    symbol = self.symbols[0].upper()
                    data = message
                else:
                    logger.warning("Single stream format received but multiple symbols configured")
                    return None
            
            # Extract bids and asks
            bids = data.get("bids", [])
            asks = data.get("asks", [])
            
            # Ensure we have valid data
            if not bids or not asks:
                logger.warning(f"Empty bids or asks for {symbol}")
                return None
            
            return OrderBookData(
                symbol=symbol,
                bids=[(price, volume) for price, volume in bids],
                asks=[(price, volume) for price, volume in asks],
                timestamp=datetime.now()
            )
            
        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"Failed to parse depth message: {e}")
            return None
    
    async def stream_order_books(self) -> AsyncGenerator[OrderBookData, None]:
        """
        Stream order book data from Binance WebSocket.
        
        Yields:
            OrderBookData: Parsed order book data for monitored symbols
        """
        while self.is_running:
            try:
                if not self.websocket:
                    await self._reconnect_with_backoff()
                    continue
                
                # Receive message from WebSocket
                message_str = await self.websocket.recv()
                message = json.loads(message_str)
                
                # Parse message into OrderBookData
                order_book = self._parse_depth_message(message)
                if order_book:
                    yield order_book
                
            except ConnectionClosed:
                logger.warning("WebSocket connection closed")
                self.websocket = None
                await self._reconnect_with_backoff()
                
            except WebSocketException as e:
                logger.error(f"WebSocket error: {e}")
                self.websocket = None
                await self._reconnect_with_backoff()
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to decode JSON message: {e}")
                continue  # Skip this message and continue
                
            except Exception as e:
                logger.error(f"Unexpected error in stream_order_books: {e}")
                await asyncio.sleep(1)  # Brief pause before continuing


# Example usage and testing function
async def test_binance_client():
    """Test function to verify BinanceClient functionality."""
    symbols = [TradingSymbol.BTC_USDT, TradingSymbol.DOT_USDT, TradingSymbol.SOL_USDT]
    
    async with BinanceClient(symbols) as client:
        logger.info("Starting to stream order books...")
        
        count = 0
        async for order_book in client.stream_order_books():
            logger.info(f"Received order book for {order_book.symbol}")
            logger.info(f"Bids: {len(order_book.bids)}, Asks: {len(order_book.asks)}")
            
            count += 1
            if count >= 10:  # Stop after receiving 10 messages for testing
                break
    
    logger.info("Test completed")


if __name__ == "__main__":
    # Run test if executed directly
    asyncio.run(test_binance_client())