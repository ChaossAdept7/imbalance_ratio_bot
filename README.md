# Real-Time Order Book Imbalance Monitor

A Python-based tool for monitoring real-time order book imbalances on Binance cryptocurrency markets. This project calculates volume ratios between buyers and sellers to identify market sentiment and potential trading opportunities.

## 🔍 Overview

The Imbalance Ratio Monitor connects to Binance WebSocket streams to analyze order book data for selected cryptocurrency pairs. It calculates the imbalance ratio using the formula:

```
Imbalance Ratio = (Bid Volume - Ask Volume) / (Bid Volume + Ask Volume)
```

- **Positive values** indicate more buying pressure (bullish sentiment)
- **Negative values** indicate more selling pressure (bearish sentiment)  
- **Values near zero** indicate balanced market conditions

## 🚀 Features

- **Real-time monitoring** of multiple cryptocurrency pairs
- **WebSocket connection** to Binance for live order book data
- **Configurable thresholds** for imbalance alerts
- **Local testing tool** for standalone monitoring without Telegram bot
- **Comprehensive test suite** with unit and integration tests
- **Modern Python implementation** with async/await and type hints

## 📋 Prerequisites

- **Python 3.10 or higher**
- **Internet connection** for Binance WebSocket API
- **Terminal/Command Prompt** access

## 🛠️ Installation

### 1. Clone or Download the Project

If you have the project files, navigate to the project directory:

```bash
cd imbalance_ratio_bot
```

### 2. Create Virtual Environment (Recommended)

Create and activate a Python virtual environment to isolate dependencies:

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

Install all required Python packages:

```bash
pip install -r requirements.txt
```

This will install:
- `aiogram` - Telegram bot framework
- `aiohttp` - HTTP client library
- `pydantic` - Data validation and settings management
- `python-dotenv` - Environment variable loading
- `websockets` - WebSocket client library
- `pytest` - Testing framework
- `pytest-asyncio` - Async testing support

## ⚙️ Configuration

The system uses two configuration files:
1. **`config.toml`** - Contains non-sensitive application settings
2. **`.env`** - Contains sensitive data like API tokens and chat IDs

### Setting up Environment Variables

Create a `.env` file in the project root directory with your Telegram credentials:

```bash
# Copy the provided .env file and update with your values
cp .env.example .env
```

Edit `.env` file with your actual values:
```bash
# Telegram Bot Configuration
# Get your bot token from @BotFather on Telegram
TELEGRAM_BOT_TOKEN=your_actual_bot_token_here

# Telegram Chat IDs (comma-separated list)
# You can get your chat ID by messaging @userinfobot on Telegram
TELEGRAM_CHAT_IDS=123456789,987654321
```

**Important:** Never commit the `.env` file to version control as it contains sensitive information.

## 🚀 Usage

Once you have completed the installation and configuration steps above, you can run the project in several ways:

### Start Real-Time Monitoring

To start monitoring cryptocurrency imbalances in real-time:

```bash
# From the project root directory
python src/real_time_monitor.py
```

**Or using module syntax:**
```bash
python -m src.real_time_monitor
```

The monitor will:
1. Test all configured notifiers (Console and Telegram if configured)
2. Connect to Binance WebSocket streams
3. Monitor the symbols configured in `config.toml`
4. Send alerts when imbalance thresholds are exceeded
5. Display real-time statistics

### Stop the Monitor

To stop monitoring gracefully:
- Press `Ctrl+C` (the program will handle the shutdown properly)
- The monitor will display final statistics before exiting

### Run Tests

To run the test suite and verify everything is working correctly:

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_imbalance.py -v

# Run tests with coverage (if pytest-cov is installed)
python -m pytest tests/ -v --cov=src
```

### Default Configuration

The project includes a default `config.toml` file with the following structure:

```toml
# Configuration file for Imbalance Ratio Monitor
# This file contains non-secret configuration settings only
# Secrets like API tokens should be placed in .env file

[monitor]
# Alert threshold for imbalance ratio alerts (0.0-1.0)
# When the absolute value of imbalance ratio exceeds this threshold, an alert is triggered
imbalance_threshold = 0.9

# List of trading symbols to monitor
# Each symbol will be monitored for order book imbalances
symbols = ["BTCUSDT", "DOTUSDT", "SOLUSDT"]

# Number of order book levels to analyze (5-20)
# This determines how many bid/ask levels from Binance order book are used
depth_limit = 10

[binance]
# Binance WebSocket base URL
ws_url = "wss://stream.binance.com:9443"

[alerts]
# Cooldown period in minutes to prevent spam alerts for the same symbol
cooldown_minutes = 1

# Maximum retry attempts for failed alert notifications
max_retries = 3

# Retry delay in seconds (with exponential backoff)
retry_delay = 1.0

```