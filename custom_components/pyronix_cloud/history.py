# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Keep the panel's recent events, reading them only when they may have changed."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Final

from homeassistant.util import dt as dt_util

from pyronix_cloud import PyronixError

if TYPE_CHECKING:
    from pyronix_cloud import AreaStatus, LogEntry, PyronixClient

_LOGGER = logging.getLogger(__name__)

ENTRIES: Final = 20
REFRESH: Final = timedelta(minutes=15)
"""How often to read the log when no area has changed."""


class EventHistory:
    """The newest events of the panel's log, newest first."""

    def __init__(self) -> None:
        """Start empty; the first session reads the log."""
        self.entries: tuple[LogEntry, ...] = ()
        self._statuses: tuple[AreaStatus, ...] | None = None
        self._next: datetime | None = None

    def expire(self) -> None:
        """Read the log again in the next session, changed or not."""
        self._next = None

    async def async_refresh(self, client: PyronixClient) -> None:
        """Read the log if an area changed or it is old; a failure is ignored."""
        statuses = tuple(area.status for area in client.snapshot.areas.values())
        now = dt_util.utcnow()
        unchanged = statuses == self._statuses
        if unchanged and self._next is not None and now < self._next:
            return
        self._statuses, self._next = statuses, now + REFRESH
        try:
            entries = await client.read_log(ENTRIES)
        except PyronixError as err:
            _LOGGER.debug("Could not read the event log: %s", type(err).__name__)
            return
        self.entries = tuple(
            sorted(entries, key=lambda e: (e.when is not None, e.when), reverse=True)
        )
