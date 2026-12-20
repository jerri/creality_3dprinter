"""Object to manage fetching Creality Printer data."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import (
    CrealityPrinter,
    CrealityPrinterConnectionError,
    CrealityPrinterError,
)
from .const import (
    LOGGER,
    UPDATE_INTERVAL_NORMAL,
    UPDATE_INTERVAL_PRINTING,
    PrinterState,
)

try:
    from homeassistant.helpers.update_coordinator import UpdateFailedUnreachable
except ImportError:  # Home Assistant before 2026.12
    # Older releases log every update failure at error level; the subclass
    # only keeps this module working on those versions.

    class UpdateFailedUnreachable(UpdateFailed):
        """Failure to reach the printer."""


type Creality3DPrinterConfigEntry = ConfigEntry[Creality3DPrinterCoordinator]


class Creality3DPrinterCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch data from the printer and poll faster while it is printing."""

    config_entry: Creality3DPrinterConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: Creality3DPrinterConfigEntry,
        client: CrealityPrinter,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"Creality 3D Printer {client.host}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_NORMAL),
        )
        self.client = client
        self.device_id: str = config_entry.unique_id or config_entry.entry_id

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch the latest status from the printer."""
        try:
            data = await self.client.get_status()
        except CrealityPrinterConnectionError as err:
            # The printer is usually powered off. UpdateFailedUnreachable makes
            # the coordinator log this at info level once, instead of an error.
            self.update_interval = timedelta(seconds=UPDATE_INTERVAL_NORMAL)
            raise UpdateFailedUnreachable(str(err)) from err
        except CrealityPrinterError as err:
            # Unexpected responses are still reported as update failures.
            self.update_interval = timedelta(seconds=UPDATE_INTERVAL_NORMAL)
            raise UpdateFailed(f"Unable to fetch printer data: {err}") from err

        if data.get("state") == PrinterState.PRINTING:
            self.update_interval = timedelta(seconds=UPDATE_INTERVAL_PRINTING)
        else:
            self.update_interval = timedelta(seconds=UPDATE_INTERVAL_NORMAL)

        return data
