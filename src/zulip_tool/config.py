"""Загрузка конфигурации из .env и переменных окружения."""

from dataclasses import dataclass
from dotenv import load_dotenv

from .exceptions import ZulipConfigError

# Загружаем .env из текущей рабочей директории (где запускается скрипт/приложение)
load_dotenv()


DEFAULT_SITE = "https://chat.fhir.org"


@dataclass(frozen=True)
class ZulipConfig:
    """Конфигурация подключения к Zulip API."""

    site: str
    email: str
    api_key: str

    @property
    def site_normalized(self) -> str:
        """URL без завершающего слэша."""
        return self.site.rstrip("/")


def load_config(
    *,
    site: str | None = None,
    email: str | None = None,
    api_key: str | None = None,
    env_prefix: str = "ZULIP_",
) -> ZulipConfig:
    """
    Загружает конфигурацию из аргументов и/или переменных окружения.

    Переменные окружения: ZULIP_SITE, ZULIP_EMAIL, ZULIP_API_KEY.
    Файл .env загружается автоматически (python-dotenv).

    Если site не передан и не задан в env, используется DEFAULT_SITE (chat.fhir.org).
    """
    import os

    _site = site or os.environ.get(f"{env_prefix}SITE", "").strip() or DEFAULT_SITE
    _email = email or os.environ.get(f"{env_prefix}EMAIL", "").strip()
    _key = api_key or os.environ.get(f"{env_prefix}API_KEY", "").strip()

    if not _key:
        raise ZulipConfigError(
            "ZULIP_API_KEY не задан. Добавьте ZULIP_API_KEY в .env или передайте api_key."
        )
    if not _email:
        raise ZulipConfigError(
            "Zulip API требует email учётной записи. "
            "Добавьте ZULIP_EMAIL в .env (email бота или пользователя, которому принадлежит этот API key)."
        )

    return ZulipConfig(site=_site, email=_email, api_key=_key)
