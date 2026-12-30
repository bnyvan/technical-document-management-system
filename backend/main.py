"""Application entry point; business logic lives in services."""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from backend import database
from backend.exceptions import TDMSError
from backend.api import document_routes, revision_routes, vault_routes, audit_routes, auth_routes, record_routes, preservation_routes, policy_routes


@asynccontextmanager
async def lifespan(app):
    database.initialize()
    yield


app = FastAPI(title="TDMS", version="1.0.0", lifespan=lifespan)


@app.exception_handler(TDMSError)
async def handle_domain_error(request: Request, exc: TDMSError):
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


for module in (document_routes, revision_routes, vault_routes, audit_routes, auth_routes, record_routes, preservation_routes, policy_routes):
    app.include_router(module.router)

app.mount("/static", StaticFiles(directory=database.ROOT / "frontend"), name="static")


@app.get("/")
def home():
    return FileResponse(database.ROOT / "frontend" / "index.html", headers={"Cache-Control":"no-store"})
