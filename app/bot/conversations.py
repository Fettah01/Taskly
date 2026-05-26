"""Conversation handlers for the task-creation and edit wizards."""

import logging

from telegram import (
    Update,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from telegram.constants import ParseMode

import app.core.database as db
import app.services.ai_service as ai
from app.core.formatters import format_task_card, escape_md
from app.core.utils import parse_deadline
from app.bot.keyboards import (
    task_action_keyboard,
    edit_field_keyboard,
    main_menu_keyboard,
    back_keyboard,
    category_inline_keyboard,
    priority_inline_keyboard,
    skip_inline_keyboard,
    edit_category_keyboard,
    edit_priority_keyboard,
    edit_status_keyboard,
    edit_skip_keyboard,
)
from app.bot.utils import _delete, _safe_edit
from app.bot.constants import (
    ConversationState,
    CATEGORY_BUTTON_MAP,
    PRIORITY_BUTTON_MAP,
    STATUS_BUTTON_MAP,
)
# One-way import — conversations depends on handlers for msg_handle_task_edit entry point.
from app.bot.handlers import msg_handle_task_edit

logger = logging.getLogger(__name__)

AT_TITLE       = ConversationState.AT_TITLE
AT_DESCRIPTION = ConversationState.AT_DESCRIPTION
AT_CATEGORY    = ConversationState.AT_CATEGORY
AT_PRIORITY    = ConversationState.AT_PRIORITY
AT_DEADLINE    = ConversationState.AT_DEADLINE
AI_INPUT       = ConversationState.AI_INPUT
EDIT_FIELD     = ConversationState.EDIT_FIELD
EDIT_VALUE     = ConversationState.EDIT_VALUE


# =============================================================================
#  MODULE-LEVEL CONSTANTS
# =============================================================================

_CANCEL_KEYBOARD = ReplyKeyboardMarkup([["❌ Cancel"]], resize_keyboard=True)
_CANCEL_FILTER   = filters.TEXT & filters.Regex(r"^❌ Cancel$")

_EDIT_PROMPTS: dict = {
    "title":       "Enter the new *title:*\n\n_Type and send it\\._",
    "description": "Enter the new *description* or tap ⏭ Skip:",
    "category":    "Choose a new *category:*",
    "priority":    "Choose a new *priority:*",
    "deadline":    "Enter new *deadline* or tap ⏭ Skip:\n`2026-03-15 14:30` \\| `tomorrow` \\| `in 3 days`",
    "status":      "Choose a new *status:*",
}

_EDIT_VALUE_KEYBOARDS: dict = {
    "title":       ReplyKeyboardMarkup([["◀️ Cancel"]], resize_keyboard=True),
    "description": edit_skip_keyboard(),
    "deadline":    edit_skip_keyboard(),
    "category":    edit_category_keyboard(),
    "priority":    edit_priority_keyboard(),
    "status":      edit_status_keyboard(),
}


# =============================================================================
#  /addtask — step-by-step wizard
# =============================================================================

async def addtask_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("new_task", None)
    msg = await update.message.reply_text(
        "📝 *New Task — Step 1/5*\n\nWhat is the task *title*?\n\n"
        "_Type your answer and send it\\._",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=_CANCEL_KEYBOARD,
    )
    await _delete(update.message)
    context.user_data["wz_msg"] = msg
    return AT_TITLE


async def _wz_edit(context, text: str, reply_markup=None):
    """Update the wizard message: try edit first, fall back to delete + resend."""
    msg = context.user_data.get("wz_msg")
    if not msg:
        return
    try:
        await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN_V2, reply_markup=reply_markup)
    except Exception:
        await _delete(msg)
        new_msg = await msg.chat.send_message(
            text, parse_mode=ParseMode.MARKDOWN_V2, reply_markup=reply_markup
        )
        context.user_data["wz_msg"] = new_msg


async def addtask_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _delete(update.message)
    context.user_data["new_task"] = {"title": update.message.text.strip()}
    await _wz_edit(
        context,
        "📝 *New Task — Step 2/5*\n\n"
        f"*Title:* {escape_md(update.message.text.strip())}\n\n"
        "Add a *description* or skip:",
        reply_markup=skip_inline_keyboard(),
    )
    return AT_DESCRIPTION


async def addtask_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _delete(update.message)
    context.user_data["new_task"]["description"] = update.message.text.strip()
    task = context.user_data["new_task"]
    await _wz_edit(
        context,
        f"📝 *New Task — Step 3/5*\n\n"
        f"*Title:* {escape_md(task['title'])}\n\n"
        "Choose a *category:*",
        reply_markup=category_inline_keyboard(),
    )
    return AT_CATEGORY


async def addtask_skip_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["new_task"]["description"] = ""
    task = context.user_data["new_task"]
    await _safe_edit(
        query.message,
        f"📝 *New Task — Step 3/5*\n\n"
        f"*Title:* {escape_md(task['title'])}\n\n"
        "Choose a *category:*",
        reply_markup=category_inline_keyboard(),
    )
    return AT_CATEGORY


async def addtask_category_inline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cat = query.data.replace("wz_cat_", "")
    context.user_data["new_task"]["category"] = cat
    task = context.user_data["new_task"]
    await _safe_edit(
        query.message,
        f"📝 *New Task — Step 4/5*\n\n"
        f"*Title:* {escape_md(task['title'])}\n"
        f"*Category:* {cat.capitalize()}\n\n"
        "Set *priority:*",
        reply_markup=priority_inline_keyboard(),
    )
    return AT_PRIORITY


async def addtask_priority_inline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pri = query.data.replace("wz_pri_", "")
    context.user_data["new_task"]["priority"] = pri
    task = context.user_data["new_task"]
    await _safe_edit(
        query.message,
        f"📝 *New Task — Step 5/5*\n\n"
        f"*Title:* {escape_md(task['title'])}\n"
        f"*Category:* {task['category'].capitalize()}\n"
        f"*Priority:* {pri.capitalize()}\n\n"
        "Set a *deadline* or skip:\n"
        "`2026-03-15 14:30` \\| `tomorrow` \\| `in 3 days`",
        reply_markup=skip_inline_keyboard(),
    )
    return AT_DEADLINE


async def addtask_deadline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _delete(update.message)
    text = update.message.text.strip()
    deadline, err = parse_deadline(text)
    if err:
        await _wz_edit(context, f"⚠️ {err}\n\nOr skip:", reply_markup=skip_inline_keyboard())
        return AT_DEADLINE
    return await _finish_addtask(None, context, deadline)


async def addtask_skip_deadline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    return await _finish_addtask(query, context, deadline=None)


async def _finish_addtask(query, context, deadline):
    wz_msg  = context.user_data.get("wz_msg")
    user_id = wz_msg.chat_id if wz_msg else None

    task_data             = context.user_data["new_task"]
    task_data["deadline"] = deadline

    task_id = await db.create_task(user_id=user_id, **task_data)
    task    = await db.get_task(task_id, user_id)
    logger.info(f"Task created: ID={task_id} user={user_id} title='{task_data['title']}'")

    user_row = await db.get_user(user_id)
    user_tz  = user_row["timezone"] if user_row else "UTC"
    await _delete(wz_msg)
    msg = await wz_msg.chat.send_message(
        f"✅ *Task created\\!*\n\n{format_task_card(task, user_tz=user_tz)}",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=task_action_keyboard(),
    )
    context.user_data.pop("new_task", None)
    context.user_data.pop("wz_msg", None)
    context.user_data["active_msg"]       = msg
    context.user_data["current_task_id"]  = task_id
    return ConversationHandler.END


async def addtask_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("new_task", None)
    wz_msg = context.user_data.pop("wz_msg", None)
    if wz_msg:
        await _delete(wz_msg)
    if update.message:
        await _delete(update.message)
    await update.effective_chat.send_message(
        "❌ Cancelled\\.",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard(),
    )
    return ConversationHandler.END


# =============================================================================
#  /addtask_ai — AI flow
# =============================================================================

async def addtask_ai_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text(
        "🤖 *AI Task Creation*\n\n"
        "Describe your task in plain English:\n"
        "• _'Submit the quarterly report by Friday, urgent'_\n"
        "• _'Buy groceries tomorrow at 5 PM'_\n\n"
        "_Type your description and send it\\._",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=_CANCEL_KEYBOARD,
    )
    await _delete(update.message)
    context.user_data["wz_msg"] = msg
    return AI_INPUT


async def addtask_ai_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text    = update.message.text.strip()
    await _delete(update.message)

    wz_msg = context.user_data.get("wz_msg")
    await _safe_edit(wz_msg, "🔄 _Analyzing your task with AI\\.\\.\\._")

    user   = await db.get_user(user_id)
    tz     = user["timezone"] if user else "UTC"
    parsed = await ai.parse_task_from_text(text, tz)

    if not parsed:
        await _delete(wz_msg)
        await wz_msg.chat.send_message(
            "⚠️ Couldn't parse that task\\. Please try /addtask for manual entry\\.",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=main_menu_keyboard(),
        )
        context.user_data.pop("wz_msg", None)
        return ConversationHandler.END

    task_id = await db.create_task(user_id=user_id, **parsed)
    task    = await db.get_task(task_id, user_id)
    logger.info(f"AI task created: ID={task_id} user={user_id}")

    await _delete(wz_msg)
    msg = await wz_msg.chat.send_message(
        f"✅ *AI created your task\\!*\n\n{format_task_card(task, user_tz=tz)}\n\n"
        "_AI auto\\-detected category, priority, and deadline\\._",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=task_action_keyboard(),
    )
    context.user_data.pop("wz_msg", None)
    context.user_data["active_msg"]      = msg
    context.user_data["current_task_id"] = task_id
    return ConversationHandler.END


async def addtask_ai_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    wz_msg = context.user_data.pop("wz_msg", None)
    if wz_msg:
        await _delete(wz_msg)
    if update.message:
        await _delete(update.message)
    await update.effective_chat.send_message(
        "❌ Cancelled\\.",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard(),
    )
    return ConversationHandler.END


# =============================================================================
#  /edittask — Edit conversation
# =============================================================================

async def edittask_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Entry via /edittask <id> command."""
    args = context.args
    if args:
        try:
            task_id = int(args[0])
            user_id = update.effective_user.id
            task    = await db.get_task(task_id, user_id)
            if not task:
                await update.message.reply_text(
                    f"⚠️ Task `\\#{task_id}` not found\\.",
                    parse_mode=ParseMode.MARKDOWN_V2,
                    reply_markup=back_keyboard(),
                )
                await _delete(update.message)
                return ConversationHandler.END
            msg = await update.message.reply_text(
                f"✏️ *Editing task \\#{task_id}*\n\nWhich field do you want to change?",
                parse_mode=ParseMode.MARKDOWN_V2,
                reply_markup=edit_field_keyboard(),
            )
            await _delete(update.message)
            context.user_data["edit_id"]       = task_id
            context.user_data["edit_user_id"]  = user_id
            context.user_data["edit_orig_msg"] = msg
            return EDIT_FIELD
        except ValueError:
            pass

    await update.message.reply_text("Usage: /edittask \\<id\\>", parse_mode=ParseMode.MARKDOWN_V2)
    await _delete(update.message)
    return ConversationHandler.END


async def edittask_field_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reply-keyboard path: user tapped a field name from the field selector keyboard."""
    field = update.message.text.strip().lower()
    await _delete(update.message)
    context.user_data["edit_field"] = field

    task_id = context.user_data.get("edit_id", "?")
    orig    = context.user_data.pop("edit_orig_msg", None)
    await _delete(orig)

    new_msg = await update.effective_chat.send_message(
        f"✏️ *Editing task \\#{task_id} — {field.capitalize()}*\n\n{_EDIT_PROMPTS.get(field, '')}",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=_EDIT_VALUE_KEYBOARDS.get(
            field, ReplyKeyboardMarkup([["◀️ Cancel"]], resize_keyboard=True)
        ),
    )
    context.user_data["edit_orig_msg"] = new_msg
    return EDIT_VALUE


async def edittask_value(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reply-keyboard path: handles text input and option button presses in EDIT_VALUE."""
    raw   = update.message.text.strip()
    field = context.user_data.get("edit_field", "")
    await _delete(update.message)

    if raw == "⏭ Skip":
        value = None
    elif field == "category":
        value = CATEGORY_BUTTON_MAP.get(raw, raw)
    elif field == "priority":
        value = PRIORITY_BUTTON_MAP.get(raw, raw)
    elif field == "status":
        value = STATUS_BUTTON_MAP.get(raw, raw)
    elif field == "deadline":
        value, err = parse_deadline(raw)
        if err:
            orig = context.user_data.get("edit_orig_msg")
            if orig:
                await _safe_edit(orig, f"⚠️ {err}\n\nOr tap ⏭ Skip:")
            return EDIT_VALUE
    else:
        value = raw

    return await _apply_edit(context.user_data.get("edit_orig_msg"), context, value)


async def _apply_edit(message, context, value):
    """Write the edit to DB and refresh the task card."""
    user_id = context.user_data.get("edit_user_id")
    task_id = context.user_data["edit_id"]
    field   = context.user_data["edit_field"]

    updated = await db.update_task(task_id, user_id, **{field: value})
    task    = await db.get_task(task_id, user_id)

    if updated and task:
        logger.info(f"Task edited: ID={task_id} user={user_id} field={field}")
        user_row = await db.get_user(user_id)
        user_tz  = user_row["timezone"] if user_row else "UTC"
        await _delete(message)
        msg = await message.chat.send_message(
            f"✅ *Updated\\!*\n\n{format_task_card(task, user_tz=user_tz)}",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=task_action_keyboard(),
        )
        context.user_data["active_msg"]      = msg
        context.user_data["current_task_id"] = task_id
    else:
        await _delete(message)
        await message.chat.send_message(
            "⚠️ Could not update task\\.",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=main_menu_keyboard(),
        )

    context.user_data.pop("edit_id", None)
    context.user_data.pop("edit_field", None)
    context.user_data.pop("edit_orig_msg", None)
    return ConversationHandler.END


async def edittask_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    orig = context.user_data.pop("edit_orig_msg", None)
    context.user_data.pop("edit_id", None)
    context.user_data.pop("edit_user_id", None)
    context.user_data.pop("edit_field", None)
    if orig:
        await _delete(orig)
    if update.message:
        await _delete(update.message)
    await update.effective_chat.send_message(
        "❌ Cancelled\\.",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard(),
    )
    return ConversationHandler.END


# =============================================================================
#  CONVERSATION HANDLER BUILDERS
# =============================================================================

def build_addtask_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("addtask", addtask_start),
            MessageHandler(filters.TEXT & filters.Regex(r"^➕ Add Task$"), addtask_start),
        ],
        states={
            AT_TITLE: [
                MessageHandler(_CANCEL_FILTER, addtask_cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, addtask_title),
            ],
            AT_DESCRIPTION: [
                MessageHandler(_CANCEL_FILTER, addtask_cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, addtask_description),
                CallbackQueryHandler(addtask_skip_description, pattern=r"^wz_skip$"),
            ],
            AT_CATEGORY: [
                CallbackQueryHandler(addtask_category_inline, pattern=r"^wz_cat_"),
            ],
            AT_PRIORITY: [
                CallbackQueryHandler(addtask_priority_inline, pattern=r"^wz_pri_"),
            ],
            AT_DEADLINE: [
                MessageHandler(_CANCEL_FILTER, addtask_cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, addtask_deadline),
                CallbackQueryHandler(addtask_skip_deadline, pattern=r"^wz_skip$"),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", addtask_cancel),
            MessageHandler(_CANCEL_FILTER, addtask_cancel),
        ],
        allow_reentry=True,
    )


def build_addtask_ai_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("addtask_ai", addtask_ai_start),
            MessageHandler(filters.TEXT & filters.Regex(r"^🤖 Add with AI$"), addtask_ai_start),
        ],
        states={
            AI_INPUT: [
                MessageHandler(_CANCEL_FILTER, addtask_ai_cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, addtask_ai_input),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", addtask_ai_cancel),
            MessageHandler(_CANCEL_FILTER, addtask_ai_cancel),
        ],
        allow_reentry=True,
    )


def build_edittask_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("edittask", edittask_start),
            MessageHandler(filters.TEXT & filters.Regex(r"^✏️ Edit$"), msg_handle_task_edit),
        ],
        states={
            EDIT_FIELD: [
                MessageHandler(
                    filters.TEXT & filters.Regex(r"^(Title|Description|Category|Priority|Deadline|Status)$"),
                    edittask_field_text,
                ),
            ],
            EDIT_VALUE: [
                MessageHandler(filters.TEXT & filters.Regex(r"^◀️ Cancel$"), edittask_cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, edittask_value),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", edittask_cancel),
            MessageHandler(filters.TEXT & filters.Regex(r"^◀️ Cancel$"), edittask_cancel),
        ],
        allow_reentry=True,
    )
