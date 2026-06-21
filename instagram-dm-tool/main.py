import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from database import engine, Base
from routes import webhook, api, dashboard

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(title="Instagram DM Automation", version="1.0.0")

# Create all tables on startup
Base.metadata.create_all(bind=engine)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Routers
app.include_router(webhook.router)
app.include_router(api.router)
app.include_router(dashboard.router)


@app.get("/health")
def health():
    return {"status": "ok"}
