"""Roborock cleaning-count select.

This module intentionally contains the complete feature so it can be removed when
cleaning count is supported by the official Roborock integration.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import Any

from roborock.exceptions import RoborockException
from roborock.roborock_typing import RoborockCommand

from homeassistant.components.roborock.coordinator import (
    RoborockDataUpdateCoordinator,
)
from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from .const import ENTITY_CLEANING_COUNT, ROBOROCK_DOMAIN

# The S8 exposes one or two passes. Keep options injectable so a future
# capability-based implementation can supply a different set per coordinator.
DEFAULT_CLEANING_COUNT_OPTIONS = ("1", "2")
CLEANING_COUNT_POLL_INTERVAL = timedelta(seconds=10)

_LOGGER = logging.getLogger(__name__)


async def async_setup_cleaning_count(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a cleaning-count select for the selected vacuum's V1 coordinator."""
    vacuum = entry.runtime_data
    roborock_entry = hass.config_entries.async_get_entry(vacuum.config_entry_id)
    if roborock_entry is None:
        return

    added = False

    @callback
    def async_add_coordinator_entity(coordinator: Any) -> None:
        """Add the select when Roborock provides the selected device's coordinator."""
        nonlocal added
        if (
            added
            or not isinstance(coordinator, RoborockDataUpdateCoordinator)
            or (ROBOROCK_DOMAIN, coordinator.duid) not in vacuum.device_entry.identifiers
        ):
            return

        added = True
        async_add_entities(
            [
                RoborockCleaningCountSelect(
                    coordinator,
                    vacuum.device_entry,
                    DEFAULT_CLEANING_COUNT_OPTIONS,
                )
            ]
        )

    coordinators = getattr(roborock_entry, "runtime_data", None)
    if coordinators is not None:
        for coordinator in coordinators.values():
            async_add_coordinator_entity(coordinator)

    entry.async_on_unload(
        async_dispatcher_connect(
            hass,
            f"roborock_coordinator_added_{vacuum.config_entry_id}",
            async_add_coordinator_entity,
        )
    )


class RoborockCleaningCountSelect(SelectEntity):
    """Select the number of passes for the next Roborock cleaning."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "cleaning_count"

    def __init__(
        self,
        coordinator: RoborockDataUpdateCoordinator,
        device_entry: dr.AnyDeviceEntry,
        options: tuple[str, ...],
    ) -> None:
        """Initialize the cleaning-count select."""
        self.coordinator = coordinator
        self.device_entry = device_entry
        self._attr_unique_id = f"{coordinator.duid_slug}_{ENTITY_CLEANING_COUNT}"
        self._attr_options = list(options)
        self._refresh_lock = asyncio.Lock()

    @property
    def available(self) -> bool:
        """Return whether a current repeat value is available from the robot."""
        return (
            self.coordinator.last_update_success
            and self.coordinator.properties_api.status.repeat is not None
        )

    @property
    def current_option(self) -> str | None:
        """Return the robot's actual repeat value."""
        repeat = self.coordinator.properties_api.status.repeat
        return str(repeat) if repeat is not None else None

    async def async_added_to_hass(self) -> None:
        """Subscribe to actual Roborock status updates."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )
        self.async_on_remove(
            async_track_time_interval(
                self.hass,
                self._async_refresh_repeat,
                CLEANING_COUNT_POLL_INTERVAL,
            )
        )

    async def _async_refresh_repeat(self, _: datetime) -> None:
        """Fetch repeat without overlapping a previous status request."""
        if self._refresh_lock.locked():
            return

        async with self._refresh_lock:
            try:
                await self.coordinator.properties_api.status.refresh()
            except RoborockException as err:
                _LOGGER.debug("Unable to refresh Roborock cleaning count: %s", err)
                return

        self.async_write_ha_state()

    async def async_select_option(self, option: str) -> None:
        """Set repeat on the robot and refresh its actual status."""
        try:
            await self.coordinator.properties_api.command.send(
                RoborockCommand.SET_CLEAN_REPEAT_TIMES,
                params={"repeat": int(option)},
            )
        except RoborockException as err:
            raise HomeAssistantError("Failed to set Roborock cleaning count") from err

        await self.coordinator.async_refresh()
