# app/services/outlook_service.py
import httpx
from datetime import datetime, timedelta
from app.config import settings

class OutlookCalendarService:
    _token: str | None = None
    _token_expires_at: datetime | None = None

    async def _get_access_token(self) -> str:
        if self._token and self._token_expires_at and datetime.utcnow() < self._token_expires_at:
            return self._token

        token_url = f"https://login.microsoftonline.com/{settings.ms_graph_tenant_id}/oauth2/v2.0/token"
        payload = {
            "client_id": settings.ms_graph_client_id,
            "scope": "https://graph.microsoft.com/.default",
            "client_secret": settings.ms_graph_client_secret,
            "grant_type": "client_credentials"
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(token_url, data=payload)
            resp.raise_for_status()
            data = resp.json()
            self._token = data["access_token"]
            self._token_expires_at = datetime.utcnow() + timedelta(seconds=data["expires_in"] - 300)
            return self._token

    async def create_event(self, advocate_email: str, subject: str, start: datetime, description: str = ""):
        token = await self._get_access_token()
        headers = {"Authorization": f"Bearer {token}"}
        url = f"https://graph.microsoft.com/v1.0/users/{advocate_email}/calendar/events"

        # ⚠️ Adjust if you need true all-day: use "date" instead of "dateTime"
        event = {
            "subject": subject,
            "body": {"content": description, "contentType": "Text"},
            "start": {
                "dateTime": start.isoformat(),
                "timeZone": "Europe/Vienna"
            },
            "end": {
                "dateTime": start.isoformat(),  # or add 1 hour if needed
                "timeZone": "Europe/Vienna"
            },
            "isReminderOn": True,
            "reminderMinutesBeforeStart": 1440,
            "categories": ["Legal Deadline"]
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=event, headers=headers)
            resp.raise_for_status()
            return resp.json()