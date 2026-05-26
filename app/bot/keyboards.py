"""Keyboard builders for all Telegram bot interactions."""

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)

from app.core.formatters import PRIORITY_EMOJI, STATUS_EMOJI


# =============================================================================
#  Main navigation
# =============================================================================

def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["➕ Add Task", "🤖 Add with AI"],
            ["📋 My Tasks", "📊 Stats"],
            ["🔍 Filters",  "⚙️ Timezone"],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def back_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [["◀️ Back to Menu"]],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


# =============================================================================
#  Filters and timezone
# =============================================================================

def filters_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            ["⏳ Pending", "✅ Done", "🔄 In Progress"],
            ["💼 Work", "📚 Study", "🏠 Personal"],
            ["❤️ Health", "💰 Finance"],
            ["◀️ Back to Menu"],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def timezone_keyboard() -> ReplyKeyboardMarkup:
    zones = [
        "🌍 Tashkent", "🌍 Almaty", "🌍 Dubai",    "🌍 Moscow",
        "🌍 London",   "🌍 Berlin", "🌍 New York",  "🌍 Los Angeles",
        "🌍 Tokyo",    "🌍 Sydney", "🌍 UTC",
    ]
    rows = [zones[i:i + 2] for i in range(0, len(zones), 2)]
    rows.append(["◀️ Back to Menu"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)


# =============================================================================
#  Task action keyboards
# =============================================================================

def task_action_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [["✅ Done", "✏️ Edit", "🗑️ Delete"],
         ["◀️ Back to Menu"]],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def delete_confirm_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [["🗑️ Yes, Delete", "↩️ Cancel"]],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def task_list_keyboard(tasks: list) -> InlineKeyboardMarkup:
    rows = []
    for t in tasks:
        p = PRIORITY_EMOJI.get(t["priority"], "⚪")
        s = STATUS_EMOJI.get(t["status"], "❓")
        label = f"{s}{p} #{t['id']}  {t['title'][:30]}"
        rows.append([InlineKeyboardButton(label, callback_data=f"task_view_{t['id']}")])
    return InlineKeyboardMarkup(rows)


# =============================================================================
#  Edit — field selector
# =============================================================================

def edit_field_keyboard() -> ReplyKeyboardMarkup:
    """Reply keyboard: which field to edit (entry via /edittask or ✏️ Edit button)."""
    fields = ["Title", "Description", "Category", "Priority", "Deadline", "Status"]
    rows = [fields[i:i + 2] for i in range(0, len(fields), 2)]
    rows.append(["◀️ Cancel"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)


# =============================================================================
#  Add-task wizard — inline option selectors
# =============================================================================

def category_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💼 Work",      callback_data="wz_cat_work"),
         InlineKeyboardButton("📚 Study",     callback_data="wz_cat_study")],
        [InlineKeyboardButton("🏠 Personal",  callback_data="wz_cat_personal"),
         InlineKeyboardButton("❤️ Health",    callback_data="wz_cat_health")],
        [InlineKeyboardButton("💰 Finance",   callback_data="wz_cat_finance"),
         InlineKeyboardButton("📋 General",   callback_data="wz_cat_general")],
    ])


def priority_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🔴 High",   callback_data="wz_pri_high"),
        InlineKeyboardButton("🟡 Medium", callback_data="wz_pri_medium"),
        InlineKeyboardButton("🟢 Low",    callback_data="wz_pri_low"),
    ]])


def skip_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("⏭ Skip", callback_data="wz_skip"),
    ]])


# =============================================================================
#  Edit — value option keyboards (reply)
# =============================================================================

def edit_category_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([
        ["💼 Work", "📚 Study", "🏠 Personal"],
        ["❤️ Health", "💰 Finance", "📋 General"],
        ["◀️ Cancel"],
    ], resize_keyboard=True)


def edit_priority_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([
        ["🔴 High", "🟡 Medium", "🟢 Low"],
        ["◀️ Cancel"],
    ], resize_keyboard=True)


def edit_status_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([
        ["⏳ Pending", "🔄 In Progress"],
        ["✅ Done", "❌ Cancelled"],
        ["◀️ Cancel"],
    ], resize_keyboard=True)


def edit_skip_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([["⏭ Skip", "◀️ Cancel"]], resize_keyboard=True)
