import sys, os
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field
from engine import (
    derive_password,
    generate_memorable_pepper,
    get_current_epoch,
    get_previous_epoch,
    make_fingerprint,
    make_pepper_hint,
)

app = FastAPI(title="ChronoPass")

APP_PEPPER = os.getenv("APP_PEPPER", "").strip()
if not APP_PEPPER :
    APP_PEPPER = generate_memorable_pepper()
    banner = f"""
    ========================================================================
    [!] ONE-TIME STARTUP BACKUP: APP_PEPPER AUTO-GENERATED
    Save this command to persist your pepper across container restarts:

    docker run -e APP_PEPPER={APP_PEPPER} -p 8000:8000 chronopass
    ========================================================================
    """
    print(banner, file=sys.stderr, flush=True)


class PasswordRequest(BaseModel):
    site: str = Field(..., min_length=1, max_length=255)
    login: str = Field(..., min_length=1, max_length=255)    
    passphrase: str = Field(..., min_length=1, max_length=255)    
    epoch: str | None = None    
    length: int = Field(default=16, ge=8, le=32)



@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate")
def generate(req: PasswordRequest, response: Response):
    try:
        response.headers["Cache-Control"] = "no-store"
        epoch = req.epoch if req.epoch is not None else get_current_epoch()
        password = derive_password(
            site=req.site,
            login=req.login,
            passphrase=req.passphrase,
            epoch=epoch,
            pepper=APP_PEPPER,
            length=req.length,
        )
        return {
            "epoch": epoch,
            "fingerprint": make_fingerprint(req.passphrase, APP_PEPPER),
            "pepper_hint": make_pepper_hint(APP_PEPPER),
            "password": password,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/rotate")
def rotate(req: PasswordRequest, response: Response):
    try:
        response.headers["Cache-Control"] = "no-store"
        current_epoch = req.epoch if req.epoch is not None else get_current_epoch()
        previous_epoch = get_previous_epoch(current_epoch)

        previous_password = derive_password(
            site=req.site,
            login=req.login,
            passphrase=req.passphrase,
            epoch=previous_epoch,
            pepper=APP_PEPPER,
            length=req.length,
        )
        current_password = derive_password(
            site=req.site,
            login=req.login,
            passphrase=req.passphrase,
            epoch=current_epoch,
            pepper=APP_PEPPER,
            length=req.length,
        )
        return {
            "previous_epoch": previous_epoch,
            "current_epoch": current_epoch,
            "fingerprint": make_fingerprint(req.passphrase, APP_PEPPER),
            "pepper_hint": make_pepper_hint(APP_PEPPER),
            "previous_password": previous_password,
            "current_password": current_password,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc