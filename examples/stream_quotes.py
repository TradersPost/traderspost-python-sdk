import asyncio

from traderspost import AsyncClient
from traderspost.stream_messages import QuoteUpdate, Reconnecting
from traderspost.streaming import Subscription


async def main() -> None:
    async with AsyncClient() as client:
        async with client.stream("market", Subscription.quotes(["AAPL", "BTC-USD"])) as stream:
            async for message in stream:
                if isinstance(message, QuoteUpdate):
                    quote = message.data.quote
                    print(quote.symbol, quote.bid, quote.ask)
                elif isinstance(message, Reconnecting):
                    print("reconnecting in", round(message.delay, 1), "seconds")


asyncio.run(main())
