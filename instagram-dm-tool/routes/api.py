from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from database import get_db
from models import Config, Campaign
import instagram as ig

router = APIRouter(prefix="/api")


# ── Schemas ────────────────────────────────────────────────────────────────────

class ConfigIn(BaseModel):
    access_token: str
    page_id: str
    instagram_account_id: str


class CampaignIn(BaseModel):
    post_id: str
    keywords: str
    comment_reply: str
    dm_message: str
    is_active: bool = True


# ── Config endpoints ───────────────────────────────────────────────────────────

@router.get("/config")
def get_config(db: Session = Depends(get_db)):
    config = db.query(Config).first()
    if not config:
        return {}
    return {
        "page_id": config.page_id,
        "instagram_account_id": config.instagram_account_id,
        "has_token": bool(config.access_token),
    }


@router.post("/config")
def save_config(data: ConfigIn, db: Session = Depends(get_db)):
    config = db.query(Config).first()
    if not config:
        config = Config(id=1)
        db.add(config)
    config.access_token = data.access_token
    config.page_id = data.page_id
    config.instagram_account_id = data.instagram_account_id
    db.commit()
    return {"status": "saved"}


# ── Campaign endpoints ─────────────────────────────────────────────────────────

@router.get("/campaigns")
def list_campaigns(db: Session = Depends(get_db)):
    return db.query(Campaign).order_by(Campaign.created_at.desc()).all()


@router.post("/campaigns")
async def create_campaign(data: CampaignIn, db: Session = Depends(get_db)):
    config = db.query(Config).first()
    token = config.access_token if config else None

    post_caption = ""
    post_thumbnail = ""
    if token:
        try:
            details = await ig.get_post_details(data.post_id, token)
            post_caption = details.get("caption", "")
            post_thumbnail = details.get("thumbnail", "")
        except Exception:
            pass  # Non-fatal; save campaign anyway

    campaign = Campaign(
        post_id=data.post_id,
        keywords=data.keywords,
        comment_reply=data.comment_reply,
        dm_message=data.dm_message,
        is_active=data.is_active,
        post_caption=post_caption,
        post_thumbnail=post_thumbnail,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.put("/campaigns/{campaign_id}")
async def update_campaign(campaign_id: int, data: CampaignIn, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter_by(id=campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    campaign.post_id = data.post_id
    campaign.keywords = data.keywords
    campaign.comment_reply = data.comment_reply
    campaign.dm_message = data.dm_message
    campaign.is_active = data.is_active
    db.commit()
    return campaign


@router.patch("/campaigns/{campaign_id}/toggle")
def toggle_campaign(campaign_id: int, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter_by(id=campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    campaign.is_active = not campaign.is_active
    db.commit()
    return {"is_active": campaign.is_active}


@router.delete("/campaigns/{campaign_id}")
def delete_campaign(campaign_id: int, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter_by(id=campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    db.delete(campaign)
    db.commit()
    return {"status": "deleted"}


@router.get("/post-preview")
async def post_preview(post_id: str, db: Session = Depends(get_db)):
    config = db.query(Config).first()
    if not config or not config.access_token:
        raise HTTPException(status_code=400, detail="No access token configured")
    try:
        details = await ig.get_post_details(post_id, config.access_token)
        return details
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
