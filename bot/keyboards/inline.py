"""Inline keyboards for the bot."""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Get main menu keyboard.
    
    Returns:
        InlineKeyboardMarkup: Main menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="💼 Личный кабинет", callback_data="cabinet")
    )
    builder.row(
        InlineKeyboardButton(text="👥 Мои клиенты", callback_data="clients"),
        InlineKeyboardButton(text="📧 Рассылки", callback_data="mailing")
    )
    builder.row(
        InlineKeyboardButton(text="🤖 Userbot", callback_data="userbot"),
        InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings")
    )
    builder.row(
        InlineKeyboardButton(text="ℹ️ Помощь", callback_data="help")
    )
    
    return builder.as_markup()


def get_cabinet_keyboard(has_subscription: bool = False) -> InlineKeyboardMarkup:
    """Get personal cabinet keyboard.
    
    Args:
        has_subscription: Whether user has active subscription
        
    Returns:
        InlineKeyboardMarkup: Cabinet keyboard
    """
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="💰 Пополнить баланс", callback_data="balance_deposit")
    )
    builder.row(
        InlineKeyboardButton(text="📊 Тарифы", callback_data="tariffs"),
    )
    
    if has_subscription:
        builder.row(
            InlineKeyboardButton(text="🔄 Управление подпиской", callback_data="manage_subscription")
        )
    
    builder.row(
        InlineKeyboardButton(text="🎁 Реферальная программа", callback_data="referral"),
    )
    builder.row(
        InlineKeyboardButton(text="📜 История транзакций", callback_data="transactions")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_tariffs_keyboard() -> InlineKeyboardMarkup:
    """Get tariffs selection keyboard.
    
    Returns:
        InlineKeyboardMarkup: Tariffs keyboard
    """
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🥉 Базовый (990₽/мес)", callback_data="buy_basic")
    )
    builder.row(
        InlineKeyboardButton(text="🥈 Стандарт (1990₽/мес)", callback_data="buy_standard")
    )
    builder.row(
        InlineKeyboardButton(text="🥇 Премиум (2990₽/мес)", callback_data="buy_premium")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="cabinet")
    )
    
    return builder.as_markup()


def get_clients_menu_keyboard() -> InlineKeyboardMarkup:
    """Get clients management keyboard.
    
    Returns:
        InlineKeyboardMarkup: Clients menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📋 Список клиентов", callback_data="clients_list")
    )
    builder.row(
        InlineKeyboardButton(text="➕ Добавить клиента", callback_data="client_add"),
        InlineKeyboardButton(text="📥 Импорт", callback_data="clients_import")
    )
    builder.row(
        InlineKeyboardButton(text="🔄 YClients", callback_data="yclients_sync")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_import_source_keyboard() -> InlineKeyboardMarkup:
    """Get import source selection keyboard.
    
    Returns:
        InlineKeyboardMarkup: Import source keyboard
    """
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📄 Из TXT файла", callback_data="import_txt")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="clients")
    )
    
    return builder.as_markup()


def get_back_button(callback_data: str = "main_menu") -> InlineKeyboardMarkup:
    """Get keyboard with single back button.
    
    Args:
        callback_data: Callback data for back button
        
    Returns:
        InlineKeyboardMarkup: Back button keyboard
    """
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data=callback_data)
    )
    return builder.as_markup()


def get_confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    """Get confirmation keyboard.
    
    Args:
        action: Action to confirm
        
    Returns:
        InlineKeyboardMarkup: Confirmation keyboard
    """
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"confirm_{action}"),
        InlineKeyboardButton(text="❌ Отмена", callback_data=f"cancel_{action}")
    )
    
    return builder.as_markup()


def get_pagination_keyboard(
    page: int,
    total_pages: int,
    callback_prefix: str
) -> InlineKeyboardMarkup:
    """Get pagination keyboard.
    
    Args:
        page: Current page (0-indexed)
        total_pages: Total number of pages
        callback_prefix: Prefix for callback data
        
    Returns:
        InlineKeyboardMarkup: Pagination keyboard
    """
    builder = InlineKeyboardBuilder()
    
    buttons = []
    
    if page > 0:
        buttons.append(
            InlineKeyboardButton(text="◀️", callback_data=f"{callback_prefix}:{page-1}")
        )
    
    buttons.append(
        InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore")
    )
    
    if page < total_pages - 1:
        buttons.append(
            InlineKeyboardButton(text="▶️", callback_data=f"{callback_prefix}:{page+1}")
        )
    
    builder.row(*buttons)
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="clients")
    )
    
    return builder.as_markup()

