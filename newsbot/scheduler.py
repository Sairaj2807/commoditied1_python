import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .scraper import fetch_oilprice_news
from .compare import get_new_items
from .deepseek import get_structured_analysis
from .telegram_sender import (
    send_to_unbiased_group,
    send_to_biased_group_summary,
    send_to_biased_group_article,
    send_biased_analysis_to_topics
)
from .config import TARGET_ASSETS

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def process_cycle():
    """
    Main workflow executed every 10 minutes:
      1. Scrape news (OilPrice)
      2. Detect new items
      3. For each:
          - DeepSeek analysis
          - Unbiased summary (uses excerpt if present)
          - Biased topic messages
    """
    logger.info("==== Starting scrape cycle ====")

    try:
        fetch_oilprice_news(limit=2, headless=True)
    except Exception:
        logger.exception("Scraper failed")

    try:
        new_items = get_new_items()
    except Exception:
        logger.exception("Compare failed")
        new_items = []

    if not new_items:
        logger.info("No new news this cycle.")
        return

    logger.info("Processing %d new items...", len(new_items))

    for item in new_items:
        title = item.get("title", "")
        source_text = item.get("source_text", "OilPrice")
        source_url = item.get("source_url", "")
        excerpt = item.get("excerpt", "")  # Option A: prefer excerpt as summary

        # DeepSeek structured analysis
        try:
            analysis = get_structured_analysis(
                headline=title,
                assets=TARGET_ASSETS,
                link=source_url
            )
        except Exception:
            logger.exception("DeepSeek failed")
            analysis = {
                "headline": title,
                "news_source": source_url,
                "summary": "",
                "biased_analysis": {"article": "", "conclusion": ""},
                "forecasted_impact": []
            }

        # Use excerpt as summary (Option A). If not present, use DeepSeek's summary.
        summary = excerpt.strip() if excerpt else analysis.get("summary", "")

        article = analysis.get("biased_analysis", {}).get("article", "")
        conclusion = analysis.get("biased_analysis", {}).get("conclusion", "")

        # 1) Unbiased: summary only (excerpt preferred)
        send_to_unbiased_group(
            title=title,
            source_text=source_text,
            source_url=source_url,
            summary=summary
        )

        # 2) Optionally send biased summary to biased group (commented in original)
        # send_to_biased_group_summary(...)

        # 3) Biased: article + conclusion (commented in original)
        # send_to_biased_group_article(...)

        # 4) Topic messages (include summary from excerpt or DeepSeek)
        # Merge summary back into analysis for topic messages so they show the excerpt
        analysis["summary"] = summary
        analysis["source_text"] = source_text  # ensure sender has a readable source_text
        send_biased_analysis_to_topics(analysis)

    logger.info("==== Cycle complete. Processed %d items ====", len(new_items))


def start_scheduler():
    scheduler = BlockingScheduler(timezone="Asia/Kolkata")

    # Run every 10 minutes
    scheduler.add_job(
        process_cycle,
        trigger=IntervalTrigger(minutes=10),
        id="oilprice_news_cycle",
        replace_existing=True
    )

    logger.info("Running initial cycle now...")
    process_cycle()

    logger.info("Scheduler started (interval = 10 minutes)")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")
