from enum import Enum


class ExtendedCommands(Enum):
    """Extended ccTalk command set"""
    REQUEST_STATUS = 0
    REQUEST_DEVICE_ID = 4
    REQUEST_EQUIPMENT_CATEGORY_ID = 5
    RESET = 1
    DISABLE_DEVICE = 14
    ENABLE_DEVICE = 15
    DISPENSE_COIN = 32
    DISPENSE_NOTE = 33
    POLL = 254
    REQUEST_COIN_ID = 224
    REQUEST_CHANNEL_OPERATING_MODE = 225


def get_command_name(command_id: int) -> str:
    """Get command name by ID"""
    for cmd in ExtendedCommands:
        if cmd.value == command_id:
            return cmd.name
    return f"UNKNOWN (0x{command_id:02X})"
