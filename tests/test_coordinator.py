import aiohttp

from custom_components.israel_school_days.const import DATASET_URLS, DOMAIN
from custom_components.israel_school_days.coordinator import SchoolDaysDataCoordinator

GOOD = {"schema_version": 1, "generated_at": "2026-12-09T00:00:00Z", "years": {"5787": {}}}


async def test_downloads_and_caches(hass, aioclient_mock, hass_storage):
    aioclient_mock.get(DATASET_URLS[0], json=GOOD)
    coord = SchoolDaysDataCoordinator(hass)
    await coord.async_refresh()
    assert coord.data == GOOD
    await hass.async_block_till_done()
    assert hass_storage[f"{DOMAIN}.dataset"]["data"] == GOOD


async def test_falls_back_to_second_url(hass, aioclient_mock):
    aioclient_mock.get(DATASET_URLS[0], exc=aiohttp.ClientError())
    aioclient_mock.get(DATASET_URLS[1], json=GOOD)
    coord = SchoolDaysDataCoordinator(hass)
    await coord.async_refresh()
    assert coord.data == GOOD


async def test_bad_json_keeps_previous(hass, aioclient_mock):
    aioclient_mock.get(DATASET_URLS[0], json=GOOD)
    coord = SchoolDaysDataCoordinator(hass)
    await coord.async_refresh()
    aioclient_mock.clear_requests()
    aioclient_mock.get(DATASET_URLS[0], text="<html>oops</html>")
    aioclient_mock.get(DATASET_URLS[1], text="not json")
    await coord.async_refresh()
    assert coord.data == GOOD and coord.last_update_success


async def test_first_start_offline_uses_bundled(hass, aioclient_mock):
    for url in DATASET_URLS:
        aioclient_mock.get(url, exc=aiohttp.ClientError())
    coord = SchoolDaysDataCoordinator(hass)
    await coord.async_refresh()
    assert coord.last_update_success
    assert coord.data["schema_version"] == 1 and "5787" in coord.data["years"]


async def test_uses_cache_before_bundled(hass, aioclient_mock, hass_storage):
    hass_storage[f"{DOMAIN}.dataset"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.dataset",
        "data": GOOD,
    }
    for url in DATASET_URLS:
        aioclient_mock.get(url, exc=aiohttp.ClientError())
    coord = SchoolDaysDataCoordinator(hass)
    await coord.async_refresh()
    assert coord.data == GOOD


async def test_rejects_schema_2(hass, aioclient_mock):
    aioclient_mock.get(DATASET_URLS[0], json={"schema_version": 2, "years": {}})
    aioclient_mock.get(DATASET_URLS[1], json={"schema_version": 2, "years": {}})
    coord = SchoolDaysDataCoordinator(hass)
    await coord.async_refresh()
    assert coord.data["schema_version"] == 1  # bundled copy, not the unknown schema
