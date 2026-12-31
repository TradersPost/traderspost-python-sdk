import asyncio
from typing import Set

from traderspost import AsyncClient
from traderspost.stream_messages import AppEvent, Subscribed
from traderspost.streaming import Subscription


async def main() -> None:
    seen: Set[str] = set()  # the event ids already handled

    async with AsyncClient() as client:  # the token needs the stream:events scope
        async with client.stream("events", Subscription.app_events()) as stream:
            async for message in stream:
                if isinstance(message, Subscribed):
                    print("subscribed: read what you may have missed from the REST API now")
                elif isinstance(message, AppEvent) and message.event_id not in seen:
                    seen.add(message.event_id)
                    print(message.type, message.event, message.data.trade or message.data.signal)


asyncio.run(main())
