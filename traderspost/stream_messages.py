"""The messages of a stream, typed.

Every message is a pydantic model. An event has ``type``, ``ts``, ``subscriptions``, ``context``, ``channel``, ``event``, ``occurred_at`` and
``data``, which holds named objects (``message.data.quote``, ``message.data.order``); one that does not apply is ``None``. Decimals are strings,
as in the REST API (``Decimal(message.data.quote.bid)`` when you want arithmetic). A field this version does not know is kept (``model_extra``), and
a message type it does not know, or one that does not read as its type, arrives as :class:`Unknown` with those same fields and the raw JSON, so a
new server never breaks a running stream. Enums keep a value they do not know as the raw string, like the enums of the REST models.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Dict, List, Optional, TypeVar, Union

from pydantic import BaseModel, ConfigDict, ValidationError, WrapValidator, field_validator, Field
from typing_extensions import Self

from traderspost._enums import tolerant
from traderspost.models import (
    AssetClass,
    Bar,
    BarTimeframe,
    OptionType,
    OrderClass,
    OrderInstruction,
    OrderSide,
    OrderType,
    PositionSide,
    QuoteStatus,
    StreamChannel,
    TickerAssetClass,
    TimeInForce,
    TradingMode,
)

__all__ = [
    "AccessChanged",
    "AccessData",
    "AccessRemoved",
    "AppEvent",
    "AppEventData",
    "BarData",
    "BarUpdate",
    "ErrorMessage",
    "FailureReason",
    "Fill",
    "Goodbye",
    "Hello",
    "Message",
    "Modified",
    "OrderData",
    "OrderEvent",
    "OrderUpdate",
    "Pong",
    "PositionChange",
    "PositionData",
    "PositionUpdate",
    "Quote",
    "QuoteData",
    "QuoteUpdate",
    "Reauthorized",
    "Reconnecting",
    "Snapshot",
    "SnapshotData",
    "StatusData",
    "StatusUpdate",
    "StreamAccess",
    "StreamAccount",
    "StreamAnalytics",
    "StreamBar",
    "StreamContext",
    "StreamLimits",
    "StreamOrder",
    "StreamPosition",
    "StreamSignal",
    "StreamSource",
    "StreamState",
    "StreamStatus",
    "StreamTrade",
    "Subscribed",
    "SubscribedAccount",
    "Unknown",
    "Unsubscribed",
    "parse_message",
]


@tolerant
class StreamState(str, Enum):
    """The state of an upstream connection of the stream."""

    CONNECTING = "connecting"
    OPEN = "open"
    RECONNECTING = "reconnecting"
    CLOSED = "closed"


@tolerant
class FailureReason(str, Enum):
    """Why an account or a source is not ``open``."""

    AUTH_FAILED = "auth_failed"
    CONNECTION_LIMIT = "connection_limit"
    INSUFFICIENT_SUBSCRIPTION = "insufficient_subscription"
    SYMBOL_LIMIT = "symbol_limit"
    MISCONFIGURED = "misconfigured"
    INVALID_MESSAGE = "invalid_message"
    UPSTREAM = "upstream"
    SESSION_UNAVAILABLE = "session_unavailable"
    ACCESS_REVOKED = "access_revoked"


@tolerant
class OrderEvent(str, Enum):
    """What happened to an order."""

    CREATED = "created"
    UPDATED = "updated"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELED = "canceled"
    REJECTED = "rejected"
    EXPIRED = "expired"
    REPLACED = "replaced"


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)


class StreamLimits(_Model):
    max_subscriptions: int
    max_symbols: int
    max_message_bytes: int


class StreamAccount(_Model):
    """An account the credential may stream, with the channels it may receive from it."""

    connection_account_id: str
    mode: TradingMode
    broker_slug: str
    platform_broker_slug: str
    channels: List[StreamChannel]


class StreamSource(_Model):
    """A market data feed of TradersPost, with the channels you may take from it."""

    source: str
    channels: List[StreamChannel]


def _readable(value: Any, handler: Any) -> Any:
    try:
        return handler(value)
    except ValidationError:
        return None


_T = TypeVar("_T")
_Readable = Annotated[Optional[_T], WrapValidator(_readable)]  # ``None`` when it cannot be read, so the rest of the message still is
_Time = _Readable[datetime]


class Hello(_Model):
    """The first message of a socket. ``expires_at`` is when its session ends unless it is renewed (the stream does that for you)."""

    type: str = "hello"
    ts: Optional[datetime] = None
    protocol: str
    session_id: str
    expires_at: _Time = None
    heartbeat_interval_ms: int
    limits: StreamLimits
    accounts: List[StreamAccount]
    sources: List[StreamSource] = []


class SubscribedAccount(_Model):
    connection_account_id: str
    mode: TradingMode
    broker_slug: str
    platform_broker_slug: str
    state: str
    reason: Optional[FailureReason] = None


class RejectedSymbol(_Model):
    symbol: str
    code: str


class Subscribed(_Model):
    """The answer to a subscription. Keep ``subscription_id``: the stream uses it to unsubscribe and resync."""

    type: str = "subscribed"
    ts: Optional[datetime] = None
    id: Optional[str] = None
    subscription_id: str
    channels: List[StreamChannel] = []
    accounts: List[SubscribedAccount] = []
    rejected_symbols: List[RejectedSymbol] = []
    min_interval_ms: Optional[int] = None


class Unsubscribed(_Model):
    type: str = "unsubscribed"
    ts: Optional[datetime] = None
    id: Optional[str] = None
    subscription_id: str


class Modified(_Model):
    type: str = "modified"
    ts: Optional[datetime] = None
    id: Optional[str] = None
    subscription_id: str
    rejected_symbols: List[RejectedSymbol] = []
    accounts: List[SubscribedAccount] = []


class Reauthorized(_Model):
    """The session was renewed. The stream does this by itself before ``expires_at``."""

    type: str = "reauthorized"
    ts: Optional[datetime] = None
    id: Optional[str] = None
    expires_at: _Time = None


class Pong(_Model):
    type: str = "pong"
    ts: Optional[datetime] = None
    id: Optional[str] = None


class Quote(_Model):
    """A quote. ``bid``, ``ask``, ``last`` and ``mark`` are decimal strings, ``None`` when the broker sent none."""

    symbol: str
    asset_class: TickerAssetClass
    bid: Optional[str] = None
    ask: Optional[str] = None
    last: Optional[str] = None
    mark: Optional[str] = None
    quoted_at: Optional[datetime] = None
    status: QuoteStatus
    source: Optional[str] = None
    point_value: Optional[str] = None
    min_move: Optional[str] = None
    base_min_move: Optional[str] = None
    #: For a forex pair, ``position_value``, ``gain`` and ``loss`` into the account's currency, when the broker sends them.
    account_conversion: Optional[Dict[str, Optional[str]]] = None


class StreamContext(_Model):
    """Whose a message is: a broker account (``connection_account_id``, ``mode`` and the two slugs), a market data source of TradersPost
    (``source``) or your TradersPost account (``account_id``). The fields of the other two are ``None``."""

    connection_account_id: Optional[str] = None
    mode: Optional[TradingMode] = None
    broker_slug: Optional[str] = None
    platform_broker_slug: Optional[str] = None
    source: Optional[str] = None
    account_id: Optional[str] = None


class QuoteData(_Model):
    quote: Quote


class QuoteUpdate(_Model):
    """The latest quote of a symbol, on the market endpoint."""

    type: str = "quote"
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: StreamContext
    channel: str = "quotes"
    event: Optional[str] = None
    #: When the source says it happened; ``None`` when it does not say.
    occurred_at: _Time = None
    data: QuoteData


class StreamBar(Bar):
    """A bar of the stream: the ``Bar`` that ``client.bars.list()`` returns, with the series it belongs to and whether it is over."""

    model_config = ConfigDict(extra="allow", frozen=True)

    symbol: str
    timeframe: BarTimeframe
    #: The hours the series covers: ``regular`` or ``extended`` for stocks, ``continuous`` for every other market.
    session: str
    #: False while the bar is forming.
    closed: bool

    @classmethod
    def from_dict(cls, obj: Optional[Dict[str, Any]]) -> Optional[Self]:
        """Create an instance from a dict (the one of ``Bar`` reads only the members of a ``Bar``)."""
        return None if obj is None else cls.model_validate(obj)


class BarData(_Model):
    bar: StreamBar


class BarUpdate(_Model):
    """A candlestick bar, forming or closed, on the market endpoint. It is the whole bar: replace the one you hold with the same ``data.bar.time``.

    A closed bar can be sent again, corrected. Bars missed while disconnected are not sent again: read them with ``client.bars`` after a
    :class:`Reconnecting`, once the new :class:`Subscribed` is there.
    """

    type: str = "bar"
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: StreamContext
    channel: str = "bars"
    event: Optional[str] = None
    #: When the source says it happened; ``None`` when it does not say.
    occurred_at: _Time = None
    data: BarData


class Fill(_Model):
    execution_id: Optional[str] = None
    quantity: str
    price: str


class StreamOrder(_Model):
    """An order, as REST shows it. Decimals are strings; times are ``datetime``, and one that cannot be read is None."""

    id: Optional[str] = None
    symbol: str
    asset_class: Optional[AssetClass] = None
    side: Optional[OrderSide] = None
    instruction: Optional[OrderInstruction] = None
    type: Optional[OrderType] = None
    status: str = ""
    quantity: str = "0"
    filled_quantity: str = "0"
    notional: Optional[str] = None
    estimated_quantity: Optional[str] = None
    limit_price: Optional[str] = None
    stop_price: Optional[str] = None
    trail_price: Optional[str] = None
    trail_percent: Optional[str] = None
    time_in_force: Optional[TimeInForce] = None
    good_until_date: Optional[str] = None
    extended_hours: Optional[bool] = None
    client_order_id: Optional[str] = None
    order_class: Optional[OrderClass] = None
    underlying_symbol: Optional[str] = None
    strike_price: Optional[str] = None
    option_type: Optional[OptionType] = None
    expiration_date: Optional[str] = None
    average_fill_price: Optional[str] = None
    fees: Optional[str] = None
    fee_currency: Optional[str] = None
    reject_reason: Optional[str] = None
    parent_order_id: Optional[str] = None
    replaces: Optional[str] = None
    replaced_by: Optional[str] = None
    created_at: _Time = None
    submitted_at: _Time = None
    filled_at: _Time = None
    expired_at: _Time = None
    canceled_at: _Time = None
    failed_at: _Time = None
    replaced_at: _Time = None
    legs: List[Dict[str, Any]] = []


class StreamPosition(_Model):
    symbol: str
    asset_class: Optional[AssetClass] = None
    side: Optional[PositionSide] = None
    quantity: str
    average_entry_price: Optional[str] = None
    current_price: Optional[str] = None
    unrealized_pl: Optional[str] = None
    market_value: Optional[str] = None
    cost_basis: Optional[str] = None
    lastday_price: Optional[str] = None
    unrealized_intraday_pl: Optional[str] = None
    value_currency: Optional[str] = None
    point_value: Optional[str] = None
    min_move: Optional[str] = None
    asset_id: Optional[str] = None
    ticker_id: Optional[str] = None
    underlying_symbol: Optional[str] = None
    strike_price: Optional[str] = None
    option_type: Optional[OptionType] = None
    expiration_date: Optional[str] = None


class PositionChange(_Model):
    symbol: str
    asset_class: Optional[str] = None
    side: Optional[str] = None
    quantity: str
    closed: bool = False
    average_entry_price: Optional[str] = None


class OrderData(_Model):
    """The complete order after a change, and the fill that caused it (``None`` when nothing filled)."""

    order: StreamOrder
    fill: Optional[Fill] = None


class OrderUpdate(_Model):
    """An order changed, on the trading endpoint: ``data.order`` is the complete order, ``data.fill`` what filled. ``seq`` rises by one for each
    account; a gap means you missed something."""

    type: str = "order"
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: StreamContext
    channel: str = "orders"
    event: OrderEvent
    #: When the broker says it happened; ``None`` when it does not say.
    occurred_at: _Time = None
    seq: int
    data: OrderData


class PositionData(_Model):
    position: PositionChange


class PositionUpdate(_Model):
    """A change to one position (``data.position.closed`` when it was closed), on the trading endpoint."""

    type: str = "position"
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: StreamContext
    channel: str = "positions"
    event: Optional[str] = None
    #: When the broker says it happened; ``None`` when it does not say.
    occurred_at: _Time = None
    seq: int
    data: PositionData


class SnapshotData(_Model):
    """The orders or the positions of a snapshot, by its ``channel``. The other one is ``None``."""

    orders: Optional[List[StreamOrder]] = None
    positions: Optional[List[StreamPosition]] = None


class Snapshot(_Model):
    """The full state of the ``orders`` or ``positions`` channel of one account. Replace what you hold; it is whole when ``parts`` have arrived."""

    type: str = "snapshot"
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: StreamContext
    channel: str
    event: Optional[str] = None
    occurred_at: _Time = None
    seq: int
    as_of: datetime
    reason: str
    part: int
    parts: int
    data: SnapshotData


class StreamStatus(_Model):
    """How the upstream of a channel stands. ``reason`` is ``None`` while it is ``open``, and when none is known."""

    state: StreamState
    reason: Optional[FailureReason] = None
    since: _Time = None


class StatusData(_Model):
    status: StreamStatus


class StatusUpdate(_Model):
    """The upstream of one channel is ``open``, ``reconnecting`` or ``closed``. It never closes your socket.

    ``context`` says whose it is: a broker account, a market data source (``context.source``) or, for a channel of app events, your TradersPost
    account (``context.account_id``): while that one is not ``open`` you miss events, and none of them is sent later.
    """

    type: str = "status"
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: StreamContext
    channel: StreamChannel
    event: Optional[str] = None
    #: When it entered the state, the same as ``data.status.since``.
    occurred_at: _Time = None
    data: StatusData


class StreamSignal(_Model):
    """The ids of a signal, to read it from the REST API."""

    id: str
    webhook_id: str


class StreamTrade(_Model):
    """The ids and the status of a trade, to read it from the REST API."""

    id: str
    subscription_id: str
    strategy_id: str
    status: str


class StreamAnalytics(_Model):
    """The TradersPost account whose saved Analytics results changed."""

    id: str


class AppEventData(_Model):
    """The object an app event is about, under the event's ``type``; the others are ``None``. That of a type this version does not know is in
    ``model_extra``, as JSON."""

    signal: Optional[StreamSignal] = None
    trade: Optional[StreamTrade] = None
    analytics: Optional[StreamAnalytics] = None


class AppEvent(_Model):
    """Something happened on your TradersPost account, on the events endpoint: a ``signal`` on ``signals``, a ``trade`` on ``trades``,
    ``analytics`` on ``analytics``. ``context.account_id`` is that account.

    ``type``, ``event`` and ``data`` are open: new kinds are added over time. ``data`` carries the ids to read the object with from the REST
    API. There is no replay, and an event can arrive twice: drop a repeat by its ``event_id``.
    """

    type: str
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: StreamContext
    channel: str
    event: str
    event_id: str
    occurred_at: _Time = None
    data: AppEventData

    @field_validator("context")
    @classmethod
    def _of_an_account(cls, value: StreamContext) -> StreamContext:
        if value.account_id is None:
            raise ValueError("An app event belongs to a TradersPost account.")

        return value


class AccessRemoved(_Model):
    connection_account_id: str
    mode: TradingMode
    reason: str


class StreamAccess(_Model):
    """What changed in what the credential may stream. ``grant_version`` is for equality only."""

    added: List[StreamAccount] = []
    removed: List[AccessRemoved] = []
    grant_version: int


class AccessData(_Model):
    access: StreamAccess


class AccessChanged(_Model):
    """The accounts the credential may stream changed. It is about the whole connection: ``subscriptions`` is empty, and ``context``, ``channel``,
    ``event`` and ``occurred_at`` are ``None``."""

    type: str = "access.changed"
    ts: Optional[datetime] = None
    subscriptions: List[str] = []
    context: Optional[StreamContext] = None
    channel: Optional[str] = None
    event: Optional[str] = None
    occurred_at: _Time = None
    data: AccessData


class Goodbye(_Model):
    """The server is closing. The stream waits ``reconnect_after_ms`` (and a jitter) before it reconnects, when the server says."""

    type: str = "goodbye"
    ts: Optional[datetime] = None
    reason: str
    reconnect_after_ms: Optional[int] = None


class ErrorDetail(_Model):
    field: str
    message: str


class ErrorMessage(_Model):
    """A command was refused. Branch on ``code``, not on ``message``. The socket stays open."""

    type: str = "error"
    ts: Optional[datetime] = None
    id: Optional[str] = None
    code: str
    message: str = ""
    errors: List[ErrorDetail] = []


class Reconnecting(BaseModel):
    """Made by the stream itself, not sent by the server: the socket ended and the stream will connect again after ``delay`` seconds.

    What you hold from the socket that ended is stale: the new connection starts with new snapshots.

    ``close_code`` is the WebSocket close code of the socket that ended: ``1006`` when it ended without one (the connection was lost), and
    ``None`` when there was no socket (the session could not be opened or the handshake was refused: ``cause`` says which).

    ``error`` is what was raised when the session or the connection could not be opened, with its own cause (a token provider that
    failed is the ``__cause__`` of a ``ConfigurationError``); ``None`` for a socket that was closed.
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    type: str = "reconnecting"
    attempt: int
    delay: float
    close_code: Optional[int] = None
    cause: str = ""
    error: Optional[BaseException] = Field(default=None, exclude=True)


class Unknown(BaseModel):
    """A message this version does not know (or one that did not read as its type). ``raw`` is the JSON as it came.

    The other fields are those of every event, ``data`` as JSON. Each is ``None`` when the message has none that can be read: it may be no event."""

    model_config = ConfigDict(frozen=True)

    type: _Readable[str] = None
    ts: _Time = None
    subscriptions: _Readable[List[str]] = None
    context: _Readable[StreamContext] = None
    channel: _Readable[str] = None
    event: _Readable[str] = None
    occurred_at: _Time = None
    data: _Readable[Dict[str, Any]] = None
    raw: Dict[str, Any]


Message = Union[
    Hello,
    Subscribed,
    Unsubscribed,
    Modified,
    Reauthorized,
    Pong,
    QuoteUpdate,
    BarUpdate,
    OrderUpdate,
    PositionUpdate,
    Snapshot,
    AppEvent,
    StatusUpdate,
    AccessChanged,
    Goodbye,
    ErrorMessage,
    Reconnecting,
    Unknown,
]

_TYPES: Dict[str, type[_Model]] = {
    "hello": Hello,
    "subscribed": Subscribed,
    "unsubscribed": Unsubscribed,
    "modified": Modified,
    "reauthorized": Reauthorized,
    "pong": Pong,
    "quote": QuoteUpdate,
    "bar": BarUpdate,
    "order": OrderUpdate,
    "position": PositionUpdate,
    "snapshot": Snapshot,
    "status": StatusUpdate,
    "access.changed": AccessChanged,
    "goodbye": Goodbye,
    "error": ErrorMessage,
}


def parse_message(raw: Dict[str, Any]) -> Message:
    """The typed message of a JSON object; :class:`Unknown` when the type is not known or the message does not read as its type.

    A type no other message claims is an :class:`AppEvent` when it has the shape of one, so a new kind of event needs no new version."""
    kind = raw.get("type")
    model = (_TYPES.get(kind) if isinstance(kind, str) else None) or AppEvent

    try:
        return model.model_validate(raw)  # type: ignore[return-value]
    except ValidationError:
        return Unknown.model_validate({**raw, "raw": raw})
