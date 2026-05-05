"""FastAPI application entry point"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.webhook import router as webhook_router
from app.config import settings
import logging

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Hawkins WhatsApp RAG Bot",
    description="AI-powered customer support for Hawkins Cookers using RAG",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"]
)

# Include routers
app.include_router(webhook_router, prefix="/api/v1", tags=["WhatsApp"])


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "service": "Hawkins WhatsApp RAG Bot",
        "status": "running",
        "version": "1.0.0"
    }


@app.on_event("startup")
async def startup_event():
    """Run on startup"""
    logger.info("🚀 Hawkins WhatsApp RAG Bot starting...")
    logger.info(f"Debug mode: {settings.DEBUG}")
    logger.info(f"Server: {settings.APP_HOST}:{settings.APP_PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on shutdown"""
    logger.info("🛑 Hawkins WhatsApp RAG Bot shutting down")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG
    )
