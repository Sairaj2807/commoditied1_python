import requests
import json
import re
import logging
from .config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_URL,
    DEEPSEEK_MODEL
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

PROMPT_TEMPLATE = """
You are a financial news analyst. I will provide:

* A news headline
* A set of related assets
* The source link

Your tasks:

1. Summarize the news in 3–5 lines.
2. Always generate a *biased version* of the news with forecast + reasoning.

   * Provide a *forecast of the likely impact* of this news on each given asset (Positive/Negative/Neutral).
   * *Justify the forecast* using fundamentals, sentiment, supply-demand, or historical patterns.
   * *Conclude with an assertive short-term statement* on the overall expected market reaction.

Return everything in the following JSON structure:

{
  "headline": "<news title>",
  "news_source": "<news link>",
  "summary": "<3–5 line summary>",
  "biased_analysis": {
    "article": "<biased forecast article with reasoning>",
    "conclusion": "<assertive short-term impact statement>"
  },
  "forecasted_impact": [
    {
      "asset": "<asset name>",
      "impact": "Positive/Negative/Neutral",
      "reasoning": "<detailed explanation>"
    }
  ]
}

Only return valid JSON. Do NOT include code fences or commentary.
"""


def _coerce_json(text: str):
    """Attempts to safely extract JSON from model output, even if wrapped."""
    if not text:
        return None

    # DIRECT ATTEMPT
    try:
        return json.loads(text)
    except:
        pass

    # TRY GRABBING THE FIRST {...} BLOCK
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if m:
        candidate = m.group(0)
        try:
            return json.loads(candidate)
        except:
            pass

    # REMOVE CODE FENCES
    stripped = text.strip()
    stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
    stripped = re.sub(r"```$", "", stripped)

    # FINAL ATTEMPT
    try:
        return json.loads(stripped)
    except:
        return None


def get_structured_analysis(headline: str, assets: list, link: str) -> dict:
    """
    Makes a single DeepSeek request.
    No retries.
    JSON parsed using reference method.
    """
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You analyze crypto/forex/macroeconomic news and return only valid JSON."
            },
            {"role": "user", "content": PROMPT_TEMPLATE},
            {
                "role": "user",
                "content": json.dumps({
                    "headline": headline,
                    "assets": assets,
                    "news_source": link
                })
            }
        ]
    }

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(DEEPSEEK_URL, headers=headers, json=payload, timeout=120)
        logger.info("DeepSeek Status: %s", resp.status_code)

        if resp.status_code == 200:
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

            if not content:
                content = data.get("choices", [{}])[0].get("text", "") or ""

            parsed = _coerce_json(content)
            if isinstance(parsed, dict):
                return parsed

            logger.warning("DeepSeek returned non-JSON content:\n%s", content[:500])

        else:
            logger.error("DeepSeek Error: %s", resp.text[:500])

    except Exception as e:
        logger.exception("DeepSeek Exception: %s", e)

    # FALLBACK
    return {
        "headline": headline,
        "news_source": link,
        "summary": "",
        "biased_analysis": {"article": "", "conclusion": ""},
        "forecasted_impact": []
    }
