"""Event status rules (pure Python)."""

DRAFT, PENDING, PUBLISHED, ONGOING, COMPLETED, CANCELLED, ARCHIVED = (
    "draft", "pending", "published", "ongoing", "completed", "cancelled", "archived")

ALL = (DRAFT, PENDING, PUBLISHED, ONGOING, COMPLETED, CANCELLED, ARCHIVED)
PUBLIC = (PUBLISHED, ONGOING, COMPLETED)

TRANSITIONS = {
    DRAFT: {PENDING, PUBLISHED, CANCELLED},
    PENDING: {PUBLISHED, DRAFT, CANCELLED},
    PUBLISHED: {ONGOING, COMPLETED, CANCELLED},
    ONGOING: {COMPLETED, CANCELLED},
    COMPLETED: {ARCHIVED},
    CANCELLED: {ARCHIVED},
    ARCHIVED: set(),
}


def can_transition(current, new):
    return new in TRANSITIONS.get(current, set())


def effective_status(status, start, end, now):
    """Published events become ongoing/completed by the clock."""
    if status in (PUBLISHED, ONGOING):
        if now >= end:
            return COMPLETED
        if now >= start:
            return ONGOING
    return status
