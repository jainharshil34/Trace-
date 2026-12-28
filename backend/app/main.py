import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app import __version__
from app.agents.seed import seed_candidates
from app.api.autonomy import router as autonomy_router
from app.api.professional import router as professional_router
from app.api.registry import router as registry_router
from app.api.routes import router
from app.api.sandbox import router as sandbox_router
from app.api.execution import router as execution_router
from app.api.simulations import router as simulations_router
from app.simulations.lab import SimulationLab
from app.core.config import Settings
from app.core.errors import PolicyError
from app.core.logging import configure_logging
from app.database.session import build_engine, initialize_database
from app.identity.keys import RuntimeIdentities
from app.network.broker import MessageBroker
from app.orchestration.operational import OperationalRuntime
from app.services.model_manager import ModelManager
from app.sources.generate import generate
from app.sources.tools import SourceTools
from app.trust.professional import ProfessionalService


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()
    configure_logging(config.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = build_engine(config)
        identities = RuntimeIdentities()
        try:
            initialize_database(engine)
            app.state.session_factory = sessionmaker(engine, expire_on_commit=False)
            app.state.identities = identities
            app.state.broker = MessageBroker()
            app.state.models = ModelManager(config)
            source_root = config.database_path.parent / 'operational'
            generate(source_root)
            app.state.sources = SourceTools(source_root)
            app.state.runtime = OperationalRuntime(app.state.session_factory, app.state.models, identities, app.state.broker, app.state.sources)
            app.state.professional = ProfessionalService(app.state.session_factory,app.state.sources)
            app.state.runtime.professional = app.state.professional
            app.state.simulations=SimulationLab(config.database_path.parent/'simulations',app.state.session_factory)
            with app.state.session_factory() as session:
                if config.seed_synthetic_agents:
                    seed_candidates(session, identities)
                identities.resume(session)
                session.commit()
            app.state.professional.reconcile_pending()
            logging.getLogger("trace").info("SQLite initialized; synthetic workspace ready")
            yield
        finally:
            if hasattr(app.state,'simulations'): await app.state.simulations.close()
            if hasattr(app.state,'runtime'): await app.state.runtime.control.close()
            if hasattr(app.state, 'models'):
                await app.state.models.close()
            identities.close()
            engine.dispose()
            logging.getLogger("trace").info("TRACE stopped; database connections closed")

    app = FastAPI(title=config.app_name, version=__version__, lifespan=lifespan)
    app.state.settings = config
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]", "testserver"])
    app.add_middleware(CORSMiddleware, allow_origins=config.cors_origins,
                       allow_credentials=False, allow_methods=["GET", "POST", "PATCH"],
                       allow_headers=["Content-Type"])
    app.include_router(router, prefix="/api")
    app.include_router(registry_router, prefix="/api")
    app.include_router(autonomy_router, prefix="/api")
    app.include_router(professional_router,prefix='/api')
    app.include_router(sandbox_router, prefix='/api')
    app.include_router(execution_router,prefix='/api')
    app.include_router(simulations_router,prefix='/api')

    @app.exception_handler(PolicyError)
    async def policy_error(_request, error: PolicyError):
        return JSONResponse(status_code=error.status, content={"code": error.code, "detail": error.criterion})

    @app.exception_handler(IntegrityError)
    async def duplicate_record(_request, _error):
        return JSONResponse(status_code=409, content={"code": "record_integrity", "detail": "A uniqueness or foreign-key constraint prevents this record from being committed."})
    app.add_api_route("/health", lambda: {"status": "ok", "service": "trace", "version": __version__}, methods=["GET"])
    return app
