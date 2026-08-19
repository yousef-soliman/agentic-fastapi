import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.base.config import settings
from app.base.exception_handlers import register_exception_handlers
from app.base.log_config import setup_logging
from app.health.routes import health_router
from app.items.routes import category_router, item_router

logger = logging.getLogger(__name__)

if not settings.debug:
    setup_logging()


def create_app() -> FastAPI:
    app = FastAPI(debug=settings.debug)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(category_router)
    app.include_router(item_router)

    register_exception_handlers(app)
    return app
