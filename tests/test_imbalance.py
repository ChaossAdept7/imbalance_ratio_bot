import pytest
from typing import List, Tuple
from src.imbalance_calculator import ImbalanceCalculator
from src.models import ImbalanceResult


class TestImbalanceCalculator:
    """Test suite for ImbalanceCalculator class."""
    
    def setup_method(self):
        """Setup calculator instance for each test."""
        self.calculator = ImbalanceCalculator()
    
    def test_calculate_ratio_balanced_market(self):
        """Test calculation with equal bid and ask volumes."""
        bids = [("100.0", "10.0"), ("99.0", "5.0")]  # Total: 15.0
        asks = [("101.0", "10.0"), ("102.0", "5.0")]  # Total: 15.0
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        assert ratio == 0.0
    
    def test_calculate_ratio_bullish_imbalance(self):
        """Test calculation with higher bid volume (buying pressure)."""
        bids = [("100.0", "20.0"), ("99.0", "10.0")]  # Total: 30.0
        asks = [("101.0", "5.0"), ("102.0", "5.0")]   # Total: 10.0
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        expected = (30.0 - 10.0) / (30.0 + 10.0)  # 20/40 = 0.5
        assert ratio == expected
        assert ratio > 0  # Positive indicates buying pressure
    
    def test_calculate_ratio_bearish_imbalance(self):
        """Test calculation with higher ask volume (selling pressure)."""
        bids = [("100.0", "5.0"), ("99.0", "5.0")]    # Total: 10.0
        asks = [("101.0", "20.0"), ("102.0", "10.0")]  # Total: 30.0
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        expected = (10.0 - 30.0) / (10.0 + 30.0)  # -20/40 = -0.5
        assert ratio == expected
        assert ratio < 0  # Negative indicates selling pressure
    
    def test_calculate_ratio_extreme_bullish(self):
        """Test calculation with extreme buying pressure."""
        bids = [("100.0", "100.0")]  # Total: 100.0
        asks = [("101.0", "1.0")]    # Total: 1.0
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        expected = (100.0 - 1.0) / (100.0 + 1.0)  # 99/101 ≈ 0.98
        assert abs(ratio - expected) < 0.001
        assert ratio > 0.9
    
    def test_calculate_ratio_extreme_bearish(self):
        """Test calculation with extreme selling pressure."""
        bids = [("100.0", "1.0")]    # Total: 1.0
        asks = [("101.0", "100.0")]  # Total: 100.0
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        expected = (1.0 - 100.0) / (1.0 + 100.0)  # -99/101 ≈ -0.98
        assert abs(ratio - expected) < 0.001
        assert ratio < -0.9
    
    def test_calculate_ratio_zero_volumes(self):
        """Test edge case with zero volumes."""
        bids = [("100.0", "0.0")]
        asks = [("101.0", "0.0")]
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        assert ratio == 0.0
    
    def test_calculate_ratio_empty_lists(self):
        """Test edge case with empty bid/ask lists."""
        bids = []
        asks = []
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        assert ratio == 0.0
    
    def test_calculate_ratio_invalid_data(self):
        """Test error handling with invalid price/volume data."""
        bids = [("invalid", "10.0"), ("100.0", "not_a_number")]
        asks = [("101.0", "5.0")]
        
        ratio = self.calculator.calculate_ratio(bids, asks)
        assert ratio == 0.0  # Should return 0.0 for calculation errors
    
    def test_calculate_ratio_bounds_checking(self):
        """Test that ratio is always within [-1, 1] bounds."""
        # Test various scenarios to ensure bounds
        test_cases = [
            ([("100.0", "1000000.0")], [("101.0", "1.0")]),
            ([("100.0", "1.0")], [("101.0", "1000000.0")]),
            ([("100.0", "50.0")], [("101.0", "50.0")]),
        ]
        
        for bids, asks in test_cases:
            ratio = self.calculator.calculate_ratio(bids, asks)
            assert -1.0 <= ratio <= 1.0
    
    def test_calculate_imbalance_complete_result(self):
        """Test the calculate_imbalance method that returns ImbalanceResult."""
        symbol = "BTCUSDT"
        bids = [("100.0", "10.0"), ("99.0", "5.0")]  # Total: 15.0
        asks = [("101.0", "5.0"), ("102.0", "5.0")]   # Total: 10.0
        
        result = self.calculator.calculate_imbalance(symbol, bids, asks)
        
        assert isinstance(result, ImbalanceResult)
        assert result.symbol == symbol
        assert result.bid_volume == 15.0
        assert result.ask_volume == 10.0
        assert result.ratio == (15.0 - 10.0) / (15.0 + 10.0)  # 0.2
        assert result.timestamp is not None
    
    def test_calculate_imbalance_error_handling(self):
        """Test error handling in calculate_imbalance method."""
        symbol = "BTCUSDT"
        bids = [("invalid", "data")]
        asks = [("101.0", "5.0")]
        
        result = self.calculator.calculate_imbalance(symbol, bids, asks)
        
        assert isinstance(result, ImbalanceResult)
        assert result.symbol == symbol
        assert result.ratio == 0.0
        assert result.bid_volume == 0.0
        assert result.ask_volume == 0.0


if __name__ == "__main__":
    # Run tests if executed directly
    pytest.main([__file__, "-v"])