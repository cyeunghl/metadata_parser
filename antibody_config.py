"""Hardwired antibody to channel mapping."""

ANTIBODY_CHANNEL_MAP: dict[str, str] = {
    "HER2": "APC",
    "TROP2": "PE",
    "ABCB1": "PE",
    "ABCG2": "PE",
    "NAPI2B": "PE",
    "CDH17": "APC",
    "B7H4": "PE",
    "GPA33": "APC",
    "HB-44976": "APC, PE",
}

CLONE_ANTIBODY_CHANNEL_MAP: dict[str, str] = {
    **ANTIBODY_CHANNEL_MAP,
    "cMET": "FITC",
}

UNSTAINED_ANTIBODY = "HB-44976"
UNSTAINED_NOTE = "unstained control"
ALL_CHANNELS = ["APC", "PE", "FITC"]

ANTIBODY_OPTIONS: list[str] = list(ANTIBODY_CHANNEL_MAP.keys())
CLONE_ANTIBODY_OPTIONS: list[str] = list(CLONE_ANTIBODY_CHANNEL_MAP.keys())
BEAD_ANTIBODY_OPTIONS: list[str] = [
    antibody for antibody in CLONE_ANTIBODY_OPTIONS if antibody != UNSTAINED_ANTIBODY
]


def parse_channels(channel_str: str) -> list[str]:
    """Split a channel string into individual channel names."""
    return [part.strip() for part in channel_str.split(",") if part.strip()]


def format_channels(channels: list[str]) -> str:
    """Join channel names for CSV output."""
    ordered = [channel for channel in ALL_CHANNELS if channel in channels]
    return ", ".join(ordered)


def get_channel(antibody: str) -> str:
    """Return the channel for a given antibody."""
    return CLONE_ANTIBODY_CHANNEL_MAP[antibody]


def assayed_channels(suffix_antibody_map: dict[str, str]) -> list[str]:
    """Return channels used by non-unstained suffix assignments, in panel order."""
    found: set[str] = set()
    for antibody in suffix_antibody_map.values():
        antibody = antibody.strip()
        if not antibody or antibody == UNSTAINED_ANTIBODY:
            continue
        found.update(parse_channels(get_channel(antibody)))
    return [channel for channel in ALL_CHANNELS if channel in found]
