from traderspost import Client, StreamFatalError
from traderspost.stream_messages import OrderUpdate, PositionUpdate, Snapshot
from traderspost.streaming import Subscription

client = Client()

try:
    with client.stream("trading", Subscription.trading()) as stream:
        for message in stream:
            if isinstance(message, Snapshot):
                items = message.data.orders or message.data.positions or []
                print("snapshot of", message.channel, "with", len(items), "items")
            elif isinstance(message, OrderUpdate):
                order, fill = message.data.order, message.data.fill
                print(message.event, order.symbol, order.status, "filled at " + fill.price if fill else "")
            elif isinstance(message, PositionUpdate):
                position = message.data.position
                print("position", position.symbol, position.quantity)
except StreamFatalError as error:
    print("the stream was refused:", error.close_code)
