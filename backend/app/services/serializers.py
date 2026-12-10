"""把 ORM 对象转成前端需要的形状。"""

from __future__ import annotations

from ..models import Platform, Project, SubProject, User
from ..schemas import PlatformOut, ProjectOut, SubProjectOut


def project_out(project: Project, user: User, sub_project_count: int) -> ProjectOut:
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description or "",
        owner_id=project.owner_id,
        owner_name=project.owner.display_name or project.owner.username,
        platform_id=project.platform_id,
        platform_name=project.platform.name if project.platform else None,
        curb_mass=project.curb_mass,
        wheelbase=project.wheelbase,
        sub_project_count=sub_project_count,
        can_edit=project.owner_id == user.id,
        updated_at=project.updated_at,
    )


def platform_out(platform: Platform, project_count: int) -> PlatformOut:
    return PlatformOut(
        id=platform.id,
        name=platform.name,
        description=platform.description or "",
        sort_order=platform.sort_order,
        project_count=project_count,
    )


def sub_project_out(sub: SubProject) -> SubProjectOut:
    return SubProjectOut.model_validate(sub)
