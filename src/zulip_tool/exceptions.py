"""Исключения модуля Zulip Tool."""


class ZulipToolError(Exception):
    """Базовое исключение для всех ошибок модуля."""

    pass


class ZulipAuthError(ZulipToolError):
    """Неверный или просроченный API key, либо недоступный сервер (401/403)."""

    pass


class ZulipNotFoundError(ZulipToolError):
    """Стрим, топик или сообщение не найдены (404)."""

    pass


class ZulipRateLimitError(ZulipToolError):
    """Превышен лимит запросов к API (429)."""

    pass


class ZulipConfigError(ZulipToolError):
    """Ошибка конфигурации: отсутствуют обязательные параметры (API key, site, email)."""

    pass
