"""
IP Geolocation Service

Provides IP-based geolocation lookup for auto-filling profile settings
based on proxy IP address or current connection.

Uses free ip-api.com service (no API key required for limited use).
"""

import asyncio
from typing import Any
from dataclasses import dataclass

import httpx
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class GeoLocationResult:
    """Result of IP geolocation lookup."""

    success: bool
    ip: str | None = None
    country: str | None = None
    country_code: str | None = None
    region: str | None = None
    city: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    timezone: str | None = None
    isp: str | None = None
    # Derived values for profile settings
    languages: list[str] | None = None
    locale: str | None = None
    error: str | None = None


# Country code to language mapping
COUNTRY_LANGUAGE_MAP = {
    "US": ["en-US", "en"],
    "GB": ["en-GB", "en"],
    "CA": ["en-CA", "en", "fr-CA", "fr"],
    "AU": ["en-AU", "en"],
    "DE": ["de-DE", "de", "en"],
    "FR": ["fr-FR", "fr", "en"],
    "ES": ["es-ES", "es", "en"],
    "IT": ["it-IT", "it", "en"],
    "PT": ["pt-PT", "pt", "en"],
    "BR": ["pt-BR", "pt", "en"],
    "NL": ["nl-NL", "nl", "en"],
    "PL": ["pl-PL", "pl", "en"],
    "RU": ["ru-RU", "ru", "en"],
    "JP": ["ja-JP", "ja", "en"],
    "KR": ["ko-KR", "ko", "en"],
    "CN": ["zh-CN", "zh", "en"],
    "TW": ["zh-TW", "zh", "en"],
    "HK": ["zh-HK", "zh", "en"],
    "IN": ["hi-IN", "en-IN", "en"],
    "AR": ["es-AR", "es", "en"],
    "MX": ["es-MX", "es", "en"],
    "TR": ["tr-TR", "tr", "en"],
    "SA": ["ar-SA", "ar", "en"],
    "AE": ["ar-AE", "ar", "en"],
    "EG": ["ar-EG", "ar", "en"],
    "IL": ["he-IL", "he", "en"],
    "TH": ["th-TH", "th", "en"],
    "VN": ["vi-VN", "vi", "en"],
    "ID": ["id-ID", "id", "en"],
    "MY": ["ms-MY", "ms", "en"],
    "PH": ["fil-PH", "en-PH", "en"],
    "SG": ["en-SG", "zh-SG", "en"],
    "SE": ["sv-SE", "sv", "en"],
    "NO": ["nb-NO", "no", "en"],
    "DK": ["da-DK", "da", "en"],
    "FI": ["fi-FI", "fi", "en"],
    "CZ": ["cs-CZ", "cs", "en"],
    "AT": ["de-AT", "de", "en"],
    "CH": ["de-CH", "fr-CH", "it-CH", "en"],
    "BE": ["nl-BE", "fr-BE", "de-BE", "en"],
    "GR": ["el-GR", "el", "en"],
    "UA": ["uk-UA", "uk", "ru", "en"],
}

# Country code to locale mapping
COUNTRY_LOCALE_MAP = {
    "US": "en-US",
    "GB": "en-GB",
    "CA": "en-CA",
    "AU": "en-AU",
    "DE": "de-DE",
    "FR": "fr-FR",
    "ES": "es-ES",
    "IT": "it-IT",
    "PT": "pt-PT",
    "BR": "pt-BR",
    "NL": "nl-NL",
    "PL": "pl-PL",
    "RU": "ru-RU",
    "JP": "ja-JP",
    "KR": "ko-KR",
    "CN": "zh-CN",
    "TW": "zh-TW",
    "IN": "en-IN",
    "MX": "es-MX",
    "AR": "es-AR",
    "TR": "tr-TR",
    "TH": "th-TH",
    "VN": "vi-VN",
    "ID": "id-ID",
    "SE": "sv-SE",
    "NO": "nb-NO",
    "DK": "da-DK",
    "FI": "fi-FI",
    "CZ": "cs-CZ",
    "GR": "el-GR",
    "UA": "uk-UA",
}


class IPGeolocationService:
    """Service for IP-based geolocation lookups."""

    # Free API endpoint (no key required, 45 requests/minute limit)
    API_URL = "http://ip-api.com/json/{ip}?fields=status,message,country,countryCode,region,regionName,city,lat,lon,timezone,isp,query"

    # Fallback API for when primary fails
    FALLBACK_API_URL = "https://ipwho.is/{ip}"

    @classmethod
    async def lookup(cls, ip: str | None = None) -> GeoLocationResult:
        """
        Look up geolocation for an IP address.

        Args:
            ip: IP address to look up. If None, looks up current connection IP.

        Returns:
            GeoLocationResult: Geolocation information
        """
        target_ip = ip or ""

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Try primary API
                url = cls.API_URL.format(ip=target_ip)
                response = await client.get(url)

                if response.status_code == 200:
                    data = response.json()

                    if data.get("status") == "success":
                        country_code = data.get("countryCode", "")
                        return GeoLocationResult(
                            success=True,
                            ip=data.get("query"),
                            country=data.get("country"),
                            country_code=country_code,
                            region=data.get("regionName"),
                            city=data.get("city"),
                            latitude=data.get("lat"),
                            longitude=data.get("lon"),
                            timezone=data.get("timezone"),
                            isp=data.get("isp"),
                            languages=COUNTRY_LANGUAGE_MAP.get(country_code, ["en-US", "en"]),
                            locale=COUNTRY_LOCALE_MAP.get(country_code, "en-US"),
                        )
                    else:
                        return GeoLocationResult(
                            success=False,
                            error=data.get("message", "Unknown error from IP API"),
                        )

                # Try fallback API
                return await cls._fallback_lookup(client, target_ip)

        except httpx.TimeoutException:
            logger.warning("ip_geolocation_timeout", ip=target_ip)
            return GeoLocationResult(success=False, error="Request timeout")
        except Exception as e:
            logger.error("ip_geolocation_error", ip=target_ip, error=str(e))
            return GeoLocationResult(success=False, error=str(e))

    @classmethod
    async def _fallback_lookup(cls, client: httpx.AsyncClient, ip: str) -> GeoLocationResult:
        """Fallback lookup using alternative API."""
        try:
            url = cls.FALLBACK_API_URL.format(ip=ip)
            response = await client.get(url)

            if response.status_code == 200:
                data = response.json()

                if data.get("success", False):
                    country_code = data.get("country_code", "")
                    return GeoLocationResult(
                        success=True,
                        ip=data.get("ip"),
                        country=data.get("country"),
                        country_code=country_code,
                        region=data.get("region"),
                        city=data.get("city"),
                        latitude=data.get("latitude"),
                        longitude=data.get("longitude"),
                        timezone=data.get("timezone", {}).get("id") if isinstance(data.get("timezone"), dict) else None,
                        isp=data.get("connection", {}).get("isp") if isinstance(data.get("connection"), dict) else None,
                        languages=COUNTRY_LANGUAGE_MAP.get(country_code, ["en-US", "en"]),
                        locale=COUNTRY_LOCALE_MAP.get(country_code, "en-US"),
                    )

            return GeoLocationResult(success=False, error="Fallback API failed")

        except Exception as e:
            return GeoLocationResult(success=False, error=f"Fallback failed: {str(e)}")

    @classmethod
    async def lookup_proxy(cls, proxy_url: str) -> GeoLocationResult:
        """
        Look up geolocation by connecting through a proxy.

        Makes a request through the proxy to determine its exit IP.

        Args:
            proxy_url: Proxy URL (e.g., "http://user:pass@host:port")

        Returns:
            GeoLocationResult: Geolocation of the proxy exit IP
        """
        try:
            async with httpx.AsyncClient(
                timeout=15.0,
                proxy=proxy_url,
            ) as client:
                # Get our exit IP through the proxy
                response = await client.get("http://ip-api.com/json/?fields=query")

                if response.status_code == 200:
                    data = response.json()
                    exit_ip = data.get("query")

                    if exit_ip:
                        # Now look up the full geolocation for this IP
                        return await cls.lookup(exit_ip)

            return GeoLocationResult(success=False, error="Could not determine proxy exit IP")

        except httpx.ProxyError as e:
            logger.warning("proxy_connection_failed", proxy=proxy_url, error=str(e))
            return GeoLocationResult(success=False, error=f"Proxy connection failed: {str(e)}")
        except Exception as e:
            logger.error("proxy_geolocation_error", proxy=proxy_url, error=str(e))
            return GeoLocationResult(success=False, error=str(e))


async def fill_config_from_ip(
    config: dict[str, Any],
    proxy_url: str | None = None,
) -> tuple[dict[str, Any], GeoLocationResult]:
    """
    Fill profile config fields based on IP geolocation.

    Updates the following fields based on IP location:
    - locale (if fill_timezone_based_on_ip or fill_language_based_on_ip)
    - timezone_id (if fill_timezone_based_on_ip)
    - navigator.languages (if fill_language_based_on_ip)
    - geolocation.latitude/longitude (if fill_based_on_ip)

    Args:
        config: Profile configuration dictionary
        proxy_url: Optional proxy URL to use for lookup

    Returns:
        Tuple of (updated_config, geolocation_result)
    """
    # Check if any fill_based_on_ip flags are set
    fill_timezone = config.get("fill_timezone_based_on_ip", False)
    fill_language = config.get("navigator", {}).get("fill_language_based_on_ip", False)
    fill_geolocation = config.get("geolocation", {}).get("fill_based_on_ip", False)

    if not (fill_timezone or fill_language or fill_geolocation):
        return config, GeoLocationResult(success=False, error="No fill_based_on_ip flags enabled")

    # Look up geolocation
    if proxy_url:
        result = await IPGeolocationService.lookup_proxy(proxy_url)
    else:
        result = await IPGeolocationService.lookup()

    if not result.success:
        logger.warning("ip_geolocation_failed_for_fill", error=result.error)
        return config, result

    # Create a copy of config to modify
    updated_config = dict(config)

    # Fill timezone
    if fill_timezone and result.timezone:
        updated_config["timezone_id"] = result.timezone
        if result.locale:
            updated_config["locale"] = result.locale
        logger.info("filled_timezone_from_ip", timezone=result.timezone, locale=result.locale)

    # Fill languages
    if fill_language and result.languages:
        if "navigator" not in updated_config:
            updated_config["navigator"] = {}
        updated_config["navigator"] = dict(updated_config["navigator"])
        updated_config["navigator"]["languages"] = result.languages
        logger.info("filled_languages_from_ip", languages=result.languages)

    # Fill geolocation coordinates
    if fill_geolocation and result.latitude is not None and result.longitude is not None:
        if "geolocation" not in updated_config:
            updated_config["geolocation"] = {}
        updated_config["geolocation"] = dict(updated_config["geolocation"])
        updated_config["geolocation"]["latitude"] = result.latitude
        updated_config["geolocation"]["longitude"] = result.longitude
        # Also enable geolocation if coordinates are being filled
        updated_config["geolocation"]["enabled"] = True
        logger.info(
            "filled_geolocation_from_ip",
            latitude=result.latitude,
            longitude=result.longitude,
        )

    return updated_config, result
