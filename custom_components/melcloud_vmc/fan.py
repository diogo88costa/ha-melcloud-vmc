"""VMC como ventilador: velocidade e modo de ventilação."""
from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from . import VmcEntity

TO_PT = {"recovery": "Recuperação", "bypass": "Bypass", "auto": "Automático"}
FROM_PT = {v: k for k, v in TO_PT.items()}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Criar entidades."""
    async_add_entities(VmcFan(c) for c in entry.runtime_data)


class VmcFan(VmcEntity, FanEntity):
    """VMC."""

    _attr_name = None
    _attr_icon = "mdi:hvac"
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "fan")

    @property
    def _speeds(self) -> list[str]:
        return self.device.fan_speeds or ["1", "2", "3", "4"]

    @property
    def is_on(self) -> bool | None:
        return self.device.power

    @property
    def speed_count(self) -> int:
        return len(self._speeds)

    @property
    def percentage(self) -> int | None:
        if not self.device.power:
            return 0
        speed = self.device.fan_speed
        if speed not in self._speeds:
            return None
        return ordered_list_item_to_percentage(self._speeds, speed)

    @property
    def preset_modes(self) -> list[str]:
        return [TO_PT[m] for m in self.device.ventilation_modes]

    @property
    def preset_mode(self) -> str | None:
        return TO_PT.get(self.device.ventilation_mode)

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        await self.async_turn_on(percentage)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self.coordinator.async_write({"ventilation_mode": FROM_PT[preset_mode]})

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        props: dict[str, Any] = {"power": True}
        if percentage:
            props["fan_speed"] = percentage_to_ordered_list_item(
                self._speeds, percentage
            )
        if preset_mode:
            props["ventilation_mode"] = FROM_PT[preset_mode]
        await self.coordinator.async_write(props)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_write({"power": False})
