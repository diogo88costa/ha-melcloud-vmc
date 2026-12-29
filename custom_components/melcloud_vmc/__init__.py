"""VMC Mitsubishi (Lossnay) através da sessão da integração oficial MELCloud."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

from aiohttp import ClientError, ClientResponseError
from pymelcloud import get_devices

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.FAN, Platform.SENSOR]
ERRORS = (ClientError, TimeoutError)


class VmcCoordinator(DataUpdateCoordinator[None]):
    """Lê o estado de uma VMC a cada 2 minutos."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, device: Any) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"VMC {device.name}",
            update_interval=timedelta(minutes=2),
        )
        self.device = device

    async def _async_update_data(self) -> None:
        try:
            async with asyncio.timeout(30):
                await self._async_read()
        except ClientResponseError as err:
            if err.status == 401:
                # A integração oficial renova o token; recarregar para o ler.
                self.hass.config_entries.async_schedule_reload(
                    self.config_entry.entry_id
                )
            path = err.request_info.real_url.path if err.request_info else "?"
            raise UpdateFailed(f"MELCloud: HTTP {err.status} em {path}") from err
        except ERRORS as err:
            raise UpdateFailed(f"MELCloud: {err!r}") from err

    async def _async_read(self) -> None:
        """Ler só o estado.

        Device.update() pede também o relatório de energia e os modelos das
        unidades, que o MELCloud recusa (HTTP 500) em algumas VMC.
        """
        dev = self.device
        client = dev._client  # noqa: SLF001
        await client.update_confs()
        for conf in client.device_confs:
            if (
                conf.get("DeviceID") == dev.device_id
                and conf.get("BuildingID") == dev.building_id
            ):
                dev._device_conf = conf  # noqa: SLF001
        dev._state = await client.fetch_device_state(dev)  # noqa: SLF001

    async def async_write(self, properties: dict[str, Any]) -> None:
        """Enviar uma alteração à VMC."""
        try:
            async with asyncio.timeout(30):
                await self.device.set(properties)
        except ERRORS as err:
            raise HomeAssistantError("A VMC não respondeu ao MELCloud") from err
        self.async_update_listeners()


class VmcEntity(CoordinatorEntity[VmcCoordinator]):
    """Base."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: VmcCoordinator, key: str) -> None:
        super().__init__(coordinator)
        dev = coordinator.device
        self.device = dev
        self._attr_unique_id = f"{dev.device_id}-{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(dev.device_id))},
            manufacturer="Mitsubishi Electric",
            name=dev.name,
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Procurar as VMC na conta."""
    coordinators: list[VmcCoordinator] = []
    accounts = hass.config_entries.async_entries("melcloud")
    if not accounts:
        raise ConfigEntryNotReady("Falta a integração oficial MELCloud")
    try:
        for account in accounts:
            async with asyncio.timeout(20):
                devices = await get_devices(
                    account.data[CONF_TOKEN],
                    async_get_clientsession(hass),
                    conf_update_interval=timedelta(minutes=5),
                    device_set_debounce=timedelta(seconds=1),
                )
            coordinators += [
                VmcCoordinator(hass, entry, dev) for dev in devices.get("erv", [])
            ]
    except ERRORS as err:
        raise ConfigEntryNotReady(f"MELCloud: {err!r}") from err
    if not coordinators:
        raise ConfigEntryNotReady("Nenhuma VMC encontrada na conta MELCloud")
    for coordinator in coordinators:
        await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinators
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remover."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
