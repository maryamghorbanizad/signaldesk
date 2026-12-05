"""The single place where tenant isolation is decided."""
from rest_framework.exceptions import PermissionDenied

from . import roles
from .models import OrganizationMember


def org_ids_for(user, capability=None):
    if not user.is_authenticated:
        return []
    rows = OrganizationMember.objects.filter(user=user, is_active=True)
    if capability:
        rows = rows.filter(role__in=roles.roles_for(capability))
    return rows.values_list("organization_id", flat=True)


def can(user, organization_id, capability):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return org_ids_for(user, capability).filter(organization_id=organization_id).exists()


def require(user, organization_id, capability):
    if not can(user, organization_id, capability):
        raise PermissionDenied("شما به این بخش دسترسی ندارید.")
