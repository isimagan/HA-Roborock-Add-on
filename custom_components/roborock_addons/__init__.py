"""Roborock Add-ons integration for Home Assistant."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.helper_integration import async_remove_helper_devices

from .const import PLATFORMS
from .helpers import async_get_roborock_vacuums


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Roborock Add-ons from a config entry."""
    if entry.unique_id is None:
        # An existing entry needs an explicit vacuum selection via Reconfigure.
        entry.runtime_data = None
        return True

    vacuum = next(
        (
            vacuum
            for vacuum in async_get_roborock_vacuums(hass)
            if vacuum.unique_id == entry.unique_id
        ),
        None,
    )
    if vacuum is None:
        raise ConfigEntryNotReady("The selected Roborock vacuum is not registered")

    entry.runtime_data = vacuum
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Roborock Add-ons config entry."""
    if entry.runtime_data is None:
        return True
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Move existing helper entities onto their Roborock source devices."""
    if entry.version == 1 and entry.minor_version < 2:
        source_device_ids = {
            vacuum.device_entry.id for vacuum in async_get_roborock_vacuums(hass)
        }
        for source_device_id in source_device_ids:
            async_remove_helper_devices(
                hass,
                helper_config_entry_id=entry.entry_id,
                source_device_id=source_device_id,
            )
        hass.config_entries.async_update_entry(entry, minor_version=2)

    return True
