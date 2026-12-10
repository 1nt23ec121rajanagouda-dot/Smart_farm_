"""Validation of the RJ Rover Premium spectral snapshot."""
CHANNELS = ("415", "445", "480", "515", "555", "590", "630", "680", "clear", "nir")
URL = "http://192.168.4.1/data"


def integer(value, limit):
    return type(value) is int and 0 <= value <= limit


def assess(data, max_age):
    """Decide whether a poll contains a fresh stationary raw spectrum."""
    identity = ("RJ-ROVER-01", "AS7341", "live_rover", "raw_counts")
    keys = ("rover_id", "sensor_model", "data_source", "measurement_type")
    if not isinstance(data, dict) or tuple(data.get(k) for k in keys) != identity:
        return "incompatible_schema"
    if not all(integer(data.get(k), 2**32 - 1) for k in ("uptime_ms", "sample_id")):
        return "invalid_counter"
    if data.get("movement") != "S":
        return "not_stationary"
    if data.get("spectral_connected") is not True or data.get("spectral_valid") is not True:
        return "no_valid_spectrum"
    if not integer(data.get("spectral_age_ms"), max_age):
        return "stale_or_unknown_age"
    channels = data.get("spectral_data")
    if not isinstance(channels, dict) or channels.keys() != set(CHANNELS):
        return "invalid_channels"
    if not all(integer(v, 65535) for v in channels.values()):
        return "invalid_counts"
    # Digital saturation for the sketch's ATIME=29, ASTEP=599.
    if max(channels.values()) >= min(65535, (29 + 1) * (599 + 1)):
        return "at_or_above_integration_limit"
    return "eligible"
