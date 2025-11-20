import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Files
NEWS_FILE = os.path.join(BASE_DIR, "news.json")
OLD_NEWS_FILE = os.path.join(BASE_DIR, "old_news.json")
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# OilPrice
OILPRICE_BASE = "https://oilprice.com"
OILPRICE_NEWS_URL = f"{OILPRICE_BASE}/Latest-Energy-News/World-News/"

# DeepSeek (hardcoded as requested)
DEEPSEEK_API_KEY = "sk-2073e40be19b4848a6c94310d8259069"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-reasoner"
DEEPSEEK_URL = f"{DEEPSEEK_BASE_URL}/v1/chat/completions"

# Telegram config (hardcoded)
TELEGRAM_TOKEN = "7972579800:AAFkKkY-H5Y2rzxHOv2DgmDr4ByVlLbLRD8"
UNBIASED_GROUP_ID = -1003014580565
BIASED_GROUP_ID = -1002589959992

# Asset topics mapping
ASSET_TOPICS = {
    "OIL": 8,
    
    "Natural_Gas": 10,
    
    "DXY": 27,
}

# Target assets
TARGET_ASSETS = [
    "OIL",  "Natural_Gas", "DXY",
]
