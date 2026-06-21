import hmac
import hashlib
import logging
from fastapi import APIRouter, Request, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from models import Campaign, ProcessedComment, Config
import instagram as ig
import os

router = APIRouter()
logger = logging.getLogger(__name__)

WEBHOOK_VERIFY_TOKEN = os.getenv("WEBHOOK_VERIFY_TOKEN", "")
APP_SECRET = os.getenv("FACEBOOK_APP_SECRET", "")


def verify_signature(payload: bytes, signature_header: str) -> bool:
    if not signature_header or not APP_SECRET:
        return False
    expected = "sha256=" + hmac.new(
        APP_SECRET.encode(), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header)


@router.get("/webhook/instagram")
async def webhook_verify(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == WEBHOOK_VERIFY_TOKEN:
        logger.info("Webhook verified successfully")
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook/instagram")
async def webhook_receive(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    sig = request.headers.get("X-Hub-Signature-256", "")

    if APP_SECRET and not verify_signature(body, sig):
        logger.warning("Invalid webhook signature")
        raise HTTPException(status_code=403, detail="Invalid signature")

    data = await request.json()
    logger.info(f"Webhook received: {data}")

    config = db.query(Config).first()
    if not config or not config.access_token:
        logger.error("No Instagram credentials configured")
        return {"status": "no_config"}

    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "comments":
                continue

            value = change.get("value", {})
            comment_id = value.get("id")
            comment_text = value.get("text", "")
            post_id = value.get("media", {}).get("id") or value.get("post_id", "")
            commenter_id = value.get("from", {}).get("id")

            if not comment_id or not commenter_id:
                continue

            # Deduplication check
            if db.query(ProcessedComment).filter_by(comment_id=comment_id).first():
                logger.info(f"Comment {comment_id} already processed, skipping")
                continue

            # Find matching active campaign
            campaigns = db.query(Campaign).filter_by(post_id=post_id, is_active=True).all()
            matched = None
            for campaign in campaigns:
                keywords = [k.strip().lower() for k in campaign.keywords.split(",")]
                if any(kw in comment_text.lower() for kw in keywords):
                    matched = campaign
                    break

            if not matched:
                logger.info(f"No campaign match for comment: {comment_text!r} on post {post_id}")
                continue

            logger.info(f"Matched campaign {matched.id} for comment {comment_id}")

            # Mark as processed immediately to prevent duplicates from retries
            db.add(ProcessedComment(comment_id=comment_id, campaign_id=matched.id))
            db.commit()

            try:
                await ig.reply_to_comment(comment_id, matched.comment_reply, config.access_token)
            except Exception as e:
                logger.error(f"Comment reply failed: {e}")

            try:
                await ig.send_dm(commenter_id, matched.dm_message, config.access_token, config.instagram_account_id)
            except Exception as e:
                logger.error(f"DM send failed: {e}")

    return {"status": "ok"}
