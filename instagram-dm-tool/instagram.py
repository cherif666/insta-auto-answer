import httpx
import asyncio
import logging
from dotenv import load_dotenv
import os

load_dotenv()

logger = logging.getLogger(__name__)

GRAPH_API_BASE = "https://graph.facebook.com/v19.0"


def get_access_token(db_token: str | None = None) -> str:
    return db_token or os.getenv("INSTAGRAM_ACCESS_TOKEN", "")


async def _api_call(method: str, url: str, max_retries: int = 3, **kwargs) -> dict:
    """Make an API call with exponential backoff on rate limit errors."""
    for attempt in range(max_retries):
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await getattr(client, method)(url, **kwargs)
            data = response.json()
            logger.info(f"API {method.upper()} {url} → {response.status_code}: {data}")

            if response.status_code == 429 or (
                isinstance(data, dict) and data.get("error", {}).get("code") in [4, 17, 32, 613]
            ):
                wait = 2 ** attempt * 5
                logger.warning(f"Rate limited. Waiting {wait}s before retry {attempt + 1}/{max_retries}")
                await asyncio.sleep(wait)
                continue

            response.raise_for_status()
            return data

    raise Exception(f"Max retries exceeded for {url}")


async def reply_to_comment(comment_id: str, message: str, access_token: str) -> dict:
    """Post a public reply to an Instagram comment."""
    url = f"{GRAPH_API_BASE}/{comment_id}/replies"
    try:
        result = await _api_call(
            "post", url,
            params={"message": message, "access_token": access_token}
        )
        logger.info(f"Replied to comment {comment_id}: {result}")
        return result
    except Exception as e:
        logger.error(f"Failed to reply to comment {comment_id}: {e}")
        raise


async def send_dm(instagram_user_id: str, message: str, access_token: str, ig_account_id: str) -> dict:
    """Send a private DM to an Instagram user via the Messages API."""
    url = f"{GRAPH_API_BASE}/{ig_account_id}/messages"
    payload = {
        "recipient": {"id": instagram_user_id},
        "message": {"text": message},
        "access_token": access_token,
    }
    try:
        result = await _api_call("post", url, json=payload)
        logger.info(f"Sent DM to user {instagram_user_id}: {result}")
        return result
    except Exception as e:
        logger.error(f"Failed to send DM to {instagram_user_id}: {e}")
        raise


async def get_post_details(post_id: str, access_token: str) -> dict:
    """Fetch post thumbnail URL and caption from the Graph API."""
    url = f"{GRAPH_API_BASE}/{post_id}"
    try:
        result = await _api_call(
            "get", url,
            params={
                "fields": "id,caption,media_url,thumbnail_url,permalink",
                "access_token": access_token,
            }
        )
        return {
            "id": result.get("id"),
            "caption": result.get("caption", ""),
            "thumbnail": result.get("thumbnail_url") or result.get("media_url", ""),
            "permalink": result.get("permalink", ""),
        }
    except Exception as e:
        logger.error(f"Failed to get post details for {post_id}: {e}")
        raise
