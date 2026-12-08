from fastapi import FastAPI
from app.api.routes.events import router as events_router

app = FastAPI(title="Offline POS Ledger")

app.include_router(events_router)


@app.get("/health")
def health():
    return {"status": "healthy"}