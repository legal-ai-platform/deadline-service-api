# app/routers/outlook_sync.py
from fastapi import APIRouter, Query, HTTPException
from app.config import settings
import httpx
from urllib.parse import urlencode

router = APIRouter()

@router.get("/outlook/login")
async def outlook_login():
    """Redirect user to Microsoft login page."""
    params = {
        "client_id": settings.outlook_client_id,
        "response_type": "code",
        "redirect_uri": settings.outlook_redirect_uri,
        "scope": settings.outlook_scopes,
        "response_mode": "query",
    }
    auth_url = f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize?{urlencode(params)}"
    return {"auth_url": auth_url}

@router.get("/callback")
async def outlook_callback(code: str = Query(...)):
    """Exchange auth code for tokens."""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://login.microsoftonline.com/common/oauth2/v2.0/token",
            data={
                "client_id": settings.outlook_client_id,
                "client_secret": settings.outlook_client_secret,
                "code": code,
                "redirect_uri": settings.outlook_redirect_uri,
                "grant_type": "authorization_code",
                "scope": settings.outlook_scopes,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
    if resp.status_code != 200:
        raise HTTPException(400, detail=f"Token exchange failed: {resp.text}")

    tokens = resp.json()
    refresh_token = tokens.get("refresh_token")
    if not refresh_token:
        raise HTTPException(400, detail="No refresh_token in response")

    return {
        "message": "✅ Success! Save this refresh_token securely for future syncs.",
        "refresh_token": refresh_token,
        "expires_in": tokens.get("expires_in"),
        "scope": tokens.get("scope")
    }