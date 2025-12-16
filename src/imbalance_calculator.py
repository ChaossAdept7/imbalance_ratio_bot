from typing import List, Tuple, Dict, Any
from .models import ImbalanceResult


class ImbalanceCalculator:
    """Calculator for order book imbalance ratios."""
    
    def calculate_ratio(self, bids: List[Tuple[str, str]], asks: List[Tuple[str, str]]) -> float:
        """
        Calculate the imbalance ratio between bid and ask volumes.
        
        Formula: (bid_volume - ask_volume) / (bid_volume + ask_volume)
        
        Args:
            bids: List of bid price-volume pairs as strings
            asks: List of ask price-volume pairs as strings
            
        Returns:
            float: Imbalance ratio between -1.0 and 1.0
                  Positive values indicate more buying pressure
                  Negative values indicate more selling pressure
                  0.0 indicates balanced market or edge cases
        """
        try:
            # Calculate total bid volume
            bid_volume = sum(float(volume) for price, volume in bids)
            
            # Calculate total ask volume  
            ask_volume = sum(float(volume) for price, volume in asks)
            
            # Handle division by zero edge case
            total_volume = bid_volume + ask_volume
            if total_volume == 0:
                return 0.0
                
            # Calculate imbalance ratio
            ratio = (bid_volume - ask_volume) / total_volume
            
            # Ensure ratio is within expected bounds [-1, 1]
            return max(-1.0, min(1.0, ratio))
            
        except (ValueError, TypeError, ZeroDivisionError):
            # Return 0.0 for any calculation errors
            return 0.0
    
    def calculate_imbalance(self, symbol: str, bids: List[Tuple[str, str]], asks: List[Tuple[str, str]]) -> ImbalanceResult:
        """
        Calculate imbalance and return a structured result.
        
        Args:
            symbol: Trading symbol (e.g., "BTCUSDT")
            bids: List of bid price-volume pairs
            asks: List of ask price-volume pairs
            
        Returns:
            ImbalanceResult: Structured result with ratio and volume data
        """
        try:
            bid_volume = sum(float(volume) for price, volume in bids)
            ask_volume = sum(float(volume) for price, volume in asks)
            ratio = self.calculate_ratio(bids, asks)
            
            return ImbalanceResult(
                symbol=symbol,
                ratio=ratio,
                bid_volume=bid_volume,
                ask_volume=ask_volume
            )
            
        except Exception:
            # Return default result for any errors
            return ImbalanceResult(
                symbol=symbol,
                ratio=0.0,
                bid_volume=0.0,
                ask_volume=0.0
            )
    
    def calculate_detailed_imbalance(self, symbol: str, bids: List[Tuple[str, str]], asks: List[Tuple[str, str]]) -> Dict[str, Any]:
        """
        Calculate imbalance with detailed breakdown for manual validation.
        
        Args:
            symbol: Trading symbol (e.g., "BTCUSDT")
            bids: List of bid price-volume pairs
            asks: List of ask price-volume pairs
            
        Returns:
            Dict containing detailed calculation breakdown including:
            - individual bid/ask pairs
            - step-by-step volume calculations
            - formula application details
        """
        try:
            # Parse individual price-volume pairs
            bid_pairs = [(float(price), float(volume)) for price, volume in bids]
            ask_pairs = [(float(price), float(volume)) for price, volume in asks]
            
            # Calculate individual contributions and totals
            bid_contributions = [(price, volume, price * volume) for price, volume in bid_pairs]
            ask_contributions = [(price, volume, price * volume) for price, volume in ask_pairs]
            
            bid_volume = sum(volume for _, volume in bid_pairs)
            ask_volume = sum(volume for _, volume in ask_pairs)
            total_volume = bid_volume + ask_volume
            
            # Calculate ratio
            if total_volume == 0:
                ratio = 0.0
            else:
                ratio = (bid_volume - ask_volume) / total_volume
                ratio = max(-1.0, min(1.0, ratio))
            
            return {
                'symbol': symbol,
                'bids': {
                    'pairs': bid_pairs,
                    'contributions': bid_contributions,
                    'total_volume': bid_volume,
                    'count': len(bid_pairs)
                },
                'asks': {
                    'pairs': ask_pairs,
                    'contributions': ask_contributions,  
                    'total_volume': ask_volume,
                    'count': len(ask_pairs)
                },
                'calculation': {
                    'bid_volume': bid_volume,
                    'ask_volume': ask_volume,
                    'total_volume': total_volume,
                    'difference': bid_volume - ask_volume,
                    'formula': f"({bid_volume:.2f} - {ask_volume:.2f}) / {total_volume:.2f}",
                    'ratio': ratio
                },
                'result': ImbalanceResult(
                    symbol=symbol,
                    ratio=ratio,
                    bid_volume=bid_volume,
                    ask_volume=ask_volume
                )
            }
            
        except Exception as e:
            # Return error details for debugging
            return {
                'symbol': symbol,
                'error': str(e),
                'bids': {'pairs': [], 'total_volume': 0.0, 'count': 0},
                'asks': {'pairs': [], 'total_volume': 0.0, 'count': 0},
                'calculation': {'ratio': 0.0, 'error': True},
                'result': ImbalanceResult(
                    symbol=symbol,
                    ratio=0.0,
                    bid_volume=0.0,
                    ask_volume=0.0
                )
            }