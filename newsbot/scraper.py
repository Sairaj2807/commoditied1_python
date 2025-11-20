import json
import logging
import os
from datetime import datetime
import pytz
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .config import OILPRICE_NEWS_URL, NEWS_FILE, OILPRICE_BASE

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def _make_driver(headless=True):
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--log-level=3")
    options.add_argument("user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36")
    # reduce detection signals
    options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def _absolute_url(href: str) -> str:
    if not href:
        return ""
    if href.startswith("http://") or href.startswith("https://"):
        return href
    if href.startswith("/"):
        return OILPRICE_BASE + href
    return OILPRICE_BASE + "/" + href.lstrip("/")


def fetch_oilprice_news(limit: int = 2, headless: bool = True) -> list:
    """
    Scrape top 'limit' articles from OilPrice World News listing and save to NEWS_FILE.
    Each item saved as:
      {
        "title": "...",
        "source_text": "OilPrice",
        "source_url": "...",
        "excerpt": "..."
      }
    """
    driver = None
    news_list = []
    try:
        driver = _make_driver(headless=headless)
        logger.info("Loading OilPrice news page...")
        driver.get(OILPRICE_NEWS_URL)

        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.categoryArticle"))
            )
        except Exception:
            logger.warning("Timed out waiting for OilPrice articles - will parse page source fallback.")

        html = driver.page_source
        soup = BeautifulSoup(html, "lxml")
        articles = soup.select("div.categoryArticle")

        now = datetime.now(pytz.timezone("Asia/Kolkata"))
        curr_date = now.strftime("%d-%m-%Y")
        curr_time = now.strftime("%H:%M:%S")

        count = 0
        for article in articles:
            if count >= limit:
                break
            try:
                # main link
                link_tag = article.select_one("a")
                link = link_tag.get("href") if link_tag else ""

                # title
                title_tag = article.select_one("h2.categoryArticle__title")
                title = title_tag.get_text(strip=True) if title_tag else ""

                # excerpt
                excerpt_tag = article.select_one("p.categoryArticle__excerpt")
                excerpt = excerpt_tag.get_text(strip=True) if excerpt_tag else ""

                if not title:
                    continue

                source_url = _absolute_url(link)

                item = {
                    "title": title,
                    "source_text": "OilPrice",
                    "source_url": source_url,
                    "excerpt": excerpt
                }
                news_list.append(item)
                count += 1
            except Exception as e:
                logger.exception("Skipping article due to error: %s", e)

        payload = {
            "scraped_on_date": curr_date,
            "scraped_on_time": curr_time,
            "total_news": len(news_list),
            "news": news_list
        }

        # ensure directory exists
        dirname = os.path.dirname(NEWS_FILE)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)

        with open(NEWS_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=4)

        logger.info("Scraped %d news items from OilPrice.", len(news_list))
        return news_list

    except Exception as e:
        logger.exception("Fatal scrape error: %s", e)
        return []
    finally:
        if driver:
            driver.quit()
