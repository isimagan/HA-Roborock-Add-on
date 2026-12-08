"""Config flow for Roborock Add-ons."""

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig

from .const import (
    ALL_ENTITIES,
    CONF_ENABLED_ENTITIES,
    CONF_VACUUM,
    DOMAIN,
    ROBOROCK_DOMAIN,
)
from .helpers import RoborockVacuumInfo, async_get_roborock_vacuums


def _entity_fields(selected: set[str]) -> dict[vol.Optional, type[bool]]:
    """Return the fields for choosing add-on entities."""
    return {
        vol.Optional(entity, default=entity in selected): bool
        for entity in ALL_ENTITIES
    }


def _enabled_entities(user_input: dict[str, Any]) -> list[str]:
    """Return enabled entity keys from a completed form."""
    return [entity for entity in ALL_ENTITIES if user_input.get(entity, False)]


def _vacuum_selector(vacuums: list[RoborockVacuumInfo]) -> SelectSelector:
    """Offer only vacuum entities from the built-in Roborock integration."""
    return SelectSelector(
        SelectSelectorConfig(
            options=[
                {
                    "value": vacuum.unique_id,
                    "label": f"{vacuum.name} ({vacuum.entity_id})",
                }
                for vacuum in vacuums
            ]
        )
    )


class RoborockAddonsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Roborock Add-ons."""

    VERSION = 1
    MINOR_VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose a vacuum and its add-on entities."""
        if any(entry.unique_id is None for entry in self._async_current_entries()):
            return self.async_abort(reason="legacy_entry_needs_vacuum")

        if not self.hass.config_entries.async_entries(ROBOROCK_DOMAIN):
            return self.async_abort(reason="roborock_not_configured")

        vacuums = {
            vacuum.unique_id: vacuum
            for vacuum in async_get_roborock_vacuums(self.hass, include_disabled=False)
        }
        if not vacuums:
            return self.async_abort(reason="no_roborock_vacuums")

        errors: dict[str, str] = {}
        if user_input is not None:
            vacuum = vacuums.get(user_input[CONF_VACUUM])
            if vacuum is not None:
                await self.async_set_unique_id(vacuum.unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=vacuum.name,
                    data={CONF_ENABLED_ENTITIES: _enabled_entities(user_input)},
                )
            errors[CONF_VACUUM] = "vacuum_not_found"

        configured = {entry.unique_id for entry in self._async_current_entries()}
        available = [
            vacuum
            for vacuum in vacuums.values()
            if vacuum.unique_id not in configured
        ]
        if not available:
            return self.async_abort(reason="all_vacuums_configured")

        selected = set(ALL_ENTITIES if user_input is None else _enabled_entities(user_input))
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_VACUUM): _vacuum_selector(available),
                    **_entity_fields(selected),
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Assign a vacuum to an entry created before per-vacuum setup."""
        entry = self._get_reconfigure_entry()
        if entry.unique_id is not None:
            return self.async_abort(reason="vacuum_already_selected")

        vacuums = {
            vacuum.unique_id: vacuum
            for vacuum in async_get_roborock_vacuums(self.hass, include_disabled=False)
        }
        if not vacuums:
            return self.async_abort(reason="no_roborock_vacuums")

        errors: dict[str, str] = {}
        if user_input is not None:
            vacuum = vacuums.get(user_input[CONF_VACUUM])
            if vacuum is not None:
                await self.async_set_unique_id(vacuum.unique_id)
                self._abort_if_unique_id_configured()
                if entry.unique_id is not None:
                    return self.async_abort(reason="vacuum_already_selected")

                # Keep the selected device's registry entries and release the others
                # before a second Add-ons config entry can register them.
                registry = er.async_get(self.hass)
                entities = er.async_entries_for_config_entry(registry, entry.entry_id)
                for entity in entities:
                    if (
                        entity.platform == DOMAIN
                        and entity.device_id != vacuum.device_entry.id
                    ):
                        registry.async_remove(entity.entity_id)

                return self.async_update_reload_and_abort(
                    entry, unique_id=vacuum.unique_id, title=vacuum.name
                )
            errors[CONF_VACUUM] = "vacuum_not_found"

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {vol.Required(CONF_VACUUM): _vacuum_selector(list(vacuums.values()))}
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        """Return the options flow."""
        return RoborockAddonsOptionsFlow()


class RoborockAddonsOptionsFlow(OptionsFlowWithReload):
    """Handle Roborock Add-ons options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow the enabled entities to be changed."""
        if self.config_entry.unique_id is None:
            return self.async_abort(reason="legacy_entry_needs_vacuum")

        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={CONF_ENABLED_ENTITIES: _enabled_entities(user_input)},
            )

        selected = set(
            self.config_entry.options.get(
                CONF_ENABLED_ENTITIES,
                self.config_entry.data.get(CONF_ENABLED_ENTITIES, ALL_ENTITIES),
            )
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(_entity_fields(selected)),
        )
