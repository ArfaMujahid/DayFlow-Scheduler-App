from django import template

register = template.Library()


@register.filter
def get_item(mapping, key):
    if mapping is None:
        return None
    try:
        return mapping.get(key)
    except AttributeError:
        try:
            return mapping[key]
        except (TypeError, KeyError, IndexError):
            return None


@register.filter
def gap_minutes(current, next_block):
    if not current or not next_block:
        return 0
    try:
        end_minutes = current.end_time_minutes
        start_minutes = next_block.start_time_minutes
    except AttributeError:
        return 0
    return max(0, start_minutes - end_minutes)


@register.filter
def format_minutes(value):
    try:
        total = int(value)
    except (TypeError, ValueError):
        return ""
    if total <= 0:
        return "0m"
    hours, minutes = divmod(total, 60)
    if hours and minutes:
        return f"{hours}h {minutes}m"
    if hours:
        return f"{hours}h"
    return f"{minutes}m"


@register.filter
def time_of_day(value):
    try:
        total = int(value)
    except (TypeError, ValueError):
        return ""
    total = max(0, min(1439, total))
    hours, minutes = divmod(total, 60)
    return f"{hours:02d}:{minutes:02d}"
