"""Три заявки на одно время. Запуск из api: python scripts/race_rooms.py."""
import asyncio
import sys
from datetime import datetime, timedelta, timezone

import httpx


async def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    start = datetime.now(timezone.utc) + timedelta(days=30)
    data = {
        "club_id": 1, "room_id": 1, "capacity": 10,
        "starts_at": start.isoformat(), "ends_at": (start + timedelta(hours=1)).isoformat(),
    }
    async with httpx.AsyncClient(base_url=url) as client:
        responses = await asyncio.gather(*(
            client.post("/api/events", json={**data, "title": f"Заявка {n}"})
            for n in range(1, 4)
        ))
        for response in responses:
            print(response.status_code, response.text)
        for response in responses:
            if response.status_code == 201:
                await client.delete(f"/api/events/{response.json()['id']}")
        assert sorted(r.status_code for r in responses) == [201, 409, 409]


if __name__ == "__main__":
    asyncio.run(main())
