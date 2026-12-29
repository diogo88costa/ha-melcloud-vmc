"""Configuração: reutiliza a conta da integração oficial MELCloud."""
from homeassistant.config_entries import ConfigFlow

from .const import DOMAIN


class MelcloudVmcFlow(ConfigFlow, domain=DOMAIN):
    """Fluxo sem credenciais."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Confirmar e criar."""
        if not self.hass.config_entries.async_entries("melcloud"):
            return self.async_abort(reason="no_melcloud")
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="MELCloud VMC", data={})
