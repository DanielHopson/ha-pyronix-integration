# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import patch

from homeassistant.helpers import entity_registry as er

from custom_components.pyronix_cloud.const import DOMAIN
from pyronix_cloud import commands
from pyronix_cloud.testing import dump
from pyronix_cloud.testing.panel_documents import PanelDocuments as FakeDocuments

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.common import MockConfigEntry  # type: ignore[import-untyped]  # the HA test plugin ships no py.typed

    from pyronix_cloud.testing.fake_cloud import FakeCloud


def entity_id(hass: HomeAssistant, platform: str, key: str) -> str:
    found = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{dump.PANEL_ID}_{key}"
    )
    assert found is not None
    return found


def log_requests(cloud: FakeCloud) -> int:
    return sum(
        command[0] == commands.REQUEST_LOG
        for panel in cloud.panels
        for command in panel.received_commands
    )


async def test_events_are_read_at_setup_and_on_refresh(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    state = hass.states.get(entity_id(hass, "sensor", "last_event"))
    assert state is not None
    assert state.state == "Test event 20"
    assert state.attributes["events"][0] == "04/11 08:19 Test event 20"
    assert log_requests(cloud) == 1
    await loaded.runtime_data.async_refresh()
    assert log_requests(cloud) == 1  # nothing changed, so not read again
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": entity_id(hass, "button", "refresh")},
        blocking=True,
    )
    assert log_requests(cloud) == 2


async def test_a_silent_panel_log_does_not_fail_the_poll(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    with patch.object(FakeDocuments, "log", return_value=" "):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.runtime_data.last_update_success
    state = hass.states.get(entity_id(hass, "sensor", "last_event"))
    assert state is not None
    assert state.state == "unknown"
