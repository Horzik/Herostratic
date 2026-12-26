from fastapi import FastAPI
from config import (PROJECT_NAME, PROJECT_DESCRIPTION, BACKEND_CORS_ORIGINS, API_V1_STR, APP_VERSION)


def register_exception_handlers(app: FastAPI) -> None:
    # todo create and register errors related to FastApi/postgres
    return

def create_app() -> FastAPI:
    # init FastAPI with lifespan
    app = FastAPI(
        # lifespan=lifespan,
        title=PROJECT_NAME,
        description=PROJECT_DESCRIPTION,
        openapi_url=API_V1_STR,
        docs_url="/docs",
        redoc_url=None,
        generate_unique_id_function=lambda router: f"{router.tags[0]}-{router.name}" # todo wtf is this
        if router.tags
        else router.name,  # CHANGE: Added safety check
        version=f"0.1",
    )

    # Set all CORS enabled origins
    if BACKEND_CORS_ORIGINS:
        # LOG.info(f"CORS origins allowed: {settings.BACKEND_CORS_ORIGINS}")
        app.add_middleware(
            # todo, starlette or not?
            CORSMiddleware,
            # allow_origins=settings.BACKEND_CORS_ORIGINS,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.get("/", tags=["Root"])
    async def api_root():
        """
        API landing page providing service metadata and navigation links.

        Returns a JSON document with links to key API endpoints.
        """
        return {
            "title": "CarbonCube API",
            "description": "API for articles and related data regarding graffiti and vandalism",
            "version": f"{APP_VERSION}",
            "links": [
                {
                    "rel": "self",
                    "type": "application/json",
                    "title": "This document",
                    "href": "/",
                },
                {
                    "rel": "service-doc",
                    "type": "text/html",
                    "title": "API Documentation (Swagger UI)",
                    "href": "/docs",
                },
                {
                    "rel": "alternate",
                    "type": "text/html",
                    "title": "API Documentation (ReDoc)",
                    "href": "/redoc",
                },
                {
                    "rel": "service-desc",
                    "type": "application/vnd.oai.openapi+json;version=3.0",
                    "title": "OpenAPI Specification",
                    "href": f"{API_V1_STR}/openapi.json",
                },
            ],
        }

    # @app.get("/redoc", include_in_schema=False)
    # async def custom_redoc_html():
    #     return get_redoc_html(
    #         openapi_url=app.openapi_url,
    #         title=f"{app.title} - ReDoc",
    #         redoc_js_url="https://unpkg.com/redoc@latest/bundles/redoc.standalone.js",
    #     )

    # Register handlers, include the routers
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_STR)
    return app


app = create_app()

if __name__ == "__main__":
    # LOG(f"{settings.SERVER_PORT}")
    # uvicorn.run(app, host=settings.SERVER_HOST, port=settings.SERVER_PORT)
