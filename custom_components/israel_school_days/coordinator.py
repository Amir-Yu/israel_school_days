"""Shared dataset download: GitHub Pages → raw GitHub → on-disk cache → bundled copy."""

from __future__ import annotations

import json
import logging
from datetime import timedelta
from pathlib import Path

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DATASET_URLS, DOMAIN, SCHEMA_VERSION

_LOGGER = logging.getLogger(__name__)
BUNDLED = Path(__file__).parent / "data" / "school-days.json"


def _valid(data) -> bool:
    return (
        isinstance(data, dict)
        and data.get("schema_version") == SCHEMA_VERSION
        and isinstance(data.get("years"), dict)
    )


class SchoolDaysDataCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant) -> None:
        # Shared by all children: not bound to whichever child's entry happened to create it.
        super().__init__(
            hass,
            _LOGGER,
            config_entry=None,
            name=DOMAIN,
            update_interval=timedelta(hours=24),
        )
        self._store: Store[dict] = Store(hass, 1, f"{DOMAIN}.dataset")
        self._etag: str | None = None

    async def _download(self) -> dict | None:
        session = async_get_clientsession(self.hass)
        for url in DATASET_URLS:
            headers = {"If-None-Match": self._etag} if self._etag and self.data else {}
            try:
                async with session.get(
                    url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 304 and self.data:
                        return self.data
                    resp.raise_for_status()
                    data = await resp.json(content_type=None)
                    etag = resp.headers.get("ETag")
            except (TimeoutError, aiohttp.ClientError, ValueError) as err:
                _LOGGER.debug("Dataset download from %s failed: %s", url, err)
                continue
            if _valid(data):
                self._etag = etag
                return data
            _LOGGER.warning("Ignoring dataset from %s: unsupported schema", url)
        return None

    async def _async_update_data(self) -> dict:
        data = await self._download()
        if data is not None:
            if data is not self.data:
                await self._store.async_save(data)
            return data
        if self.data:
            return self.data
        cached = await self._store.async_load()
        if _valid(cached):
            return cached
        bundled = await self.hass.async_add_executor_job(
            lambda: json.loads(BUNDLED.read_text(encoding="utf-8"))
        )
        if _valid(bundled):
            return bundled
        raise UpdateFailed(
            "No usable school-days dataset (download, cache and bundled copy all failed)"
        )
