"""Role -> capability table. Pure Python so it can be tested without Django."""

OWNER, MANAGER, SALES, CONTENT, CHECKIN = "owner", "manager", "sales", "content", "checkin"
ROLES = (OWNER, MANAGER, SALES, CONTENT, CHECKIN)

CAPABILITIES = {
    "team": {OWNER},
    "events": {OWNER, MANAGER, CONTENT},
    "tickets": {OWNER, MANAGER, SALES},
    "finance": {OWNER, MANAGER, SALES},
    "attendees": {OWNER, MANAGER, SALES},
    "checkin": {OWNER, MANAGER, CHECKIN},
}


def role_can(role, capability):
    return role in CAPABILITIES[capability]


def roles_for(capability):
    return sorted(CAPABILITIES[capability])
