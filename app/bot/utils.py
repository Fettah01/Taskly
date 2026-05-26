"""app/bot/utils.py — Shared message lifecycle helpers."""

import asyncio
import logging

from telegram.error import BadRequest
from telegram.constants import ParseMode

logger = logging.getLogger(__name__)


async def _delete(message) -> None:
    """Silently delete a message (ignores errors if already deleted)."""
    if message is None:
        return
    try:
        await message.delete()
    except Exception:
        pass


async def _safe_edit(message, text: str, reply_markup=None, parse_mode=ParseMode.MARKDOWN_V2):
    """Edit a message; silently ignore 'not modified' and 48-hour edit window expiry."""
    try:
        await message.edit_text(text, parse_mode=parse_mode, reply_markup=reply_markup)
    except BadRequest as e:
        err_msg = str(e).lower()
        if "message is not modified" in err_msg:
            return
        if "message can not be edited" in err_msg or "message can't be edited" in err_msg:
            return
        raise


async def _delete_after(message, delay: float) -> None:
    """Delete a message after a delay (fire-and-forget via asyncio.create_task)."""
    await asyncio.sleep(delay)
    await _delete(message)
