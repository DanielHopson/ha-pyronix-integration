# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Ask a connected panel for its event log and wait for the answer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pyronix_cloud import commands
from pyronix_cloud.errors import PyronixTimeoutError

if TYPE_CHECKING:
    from pyronix_cloud.connection import Connection
    from pyronix_cloud.models import LogEntry
    from pyronix_cloud.panel_feed import PanelFeed


async def read_log(
    connection: Connection, feed: PanelFeed, within: float, count: int
) -> tuple[LogEntry, ...]:
    """Request ``count`` events; see :meth:`PyronixClient.read_log`."""
    payload = commands.request_log(count)
    feed.clear_log()
    await connection.send_command(payload)
    await feed.wait_until(
        lambda _: feed.log is not None,
        within,
        lambda: PyronixTimeoutError("the panel sent no event log"),
    )
    return feed.log or ()
