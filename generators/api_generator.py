"""
API endpoint generator for FastAPI and Django frameworks.
"""
from pathlib import Path
from typing import Dict, List, Optional, Any
from jinja2 import Template


class APIGenerator:
    """Generates RESTful API endpoints for various frameworks."""

    def __init__(self, framework: str = "fastapi"):
        self.framework = framework.lower()

    def generate_api(
        self,
        model: str,
        endpoints: List[str],
        output_path: Path,
        async_mode: bool = True,
        with_auth: bool = False,
        with_pagination: bool = True
    ) -> List[str]:
        """Generate API endpoints for a model."""

        output_path.mkdir(parents=True, exist_ok=True)
        files_created = []

        if self.framework == "fastapi":
            files_created.extend(self._generate_fastapi_endpoints(
                model, endpoints, output_path, async_mode, with_auth, with_pagination
            ))
        elif self.framework == "django":
            files_created.extend(self._generate_django_endpoints(
                model, endpoints, output_path, with_auth, with_pagination
            ))
        else:
            raise ValueError(f"Unsupported framework: {self.framework}")

        return files_created

    def _generate_fastapi_endpoints(
        self,
        model: str,
        endpoints: List[str],
        output_path: Path,
        async_mode: bool,
        with_auth: bool,
        with_pagination: bool
    ) -> List[str]:
        """Generate FastAPI endpoints."""

        files_created = []
        model_lower = model.lower()
        model_snake = self._to_snake_case(model)

        # Generate router file
        router_content = self._generate_fastapi_router(
            model, endpoints, async_mode, with_auth, with_pagination
        )
        router_file = output_path / f"{model_snake}_router.py"
        router_file.write_text(router_content)
        files_created.append(str(router_file))

        # Generate schemas file
        schemas_content = self._generate_fastapi_schemas(model)
        schemas_file = output_path / f"{model_snake}_schemas.py"
        schemas_file.write_text(schemas_content)
        files_created.append(str(schemas_file))

        # Generate service file
        service_content = self._generate_fastapi_service(
            model, endpoints, async_mode, with_pagination
        )
        service_file = output_path / f"{model_snake}_service.py"
        service_file.write_text(service_content)
        files_created.append(str(service_file))

        return files_created

    def _generate_fastapi_router(
        self,
        model: str,
        endpoints: List[str],
        async_mode: bool,
        with_auth: bool,
        with_pagination: bool
    ) -> str:
        """Generate FastAPI router with endpoints."""

        model_snake = self._to_snake_case(model)
        model_lower = model.lower()

        template = Template('''"""
{{ model }} API endpoints.
"""
from typing import List, Optional{% if with_pagination %}, Dict, Any{% endif %}
from fastapi import APIRouter, HTTPException, Depends{% if with_auth %}, Security{% endif %}
from pydantic import UUID4

from .{{ model_snake }}_schemas import (
    {{ model }}Response,
    {{ model }}Create,
    {{ model }}Update,
    {% if with_pagination %}PaginatedResponse{% endif %}
)
from .{{ model_snake }}_service import {{ model }}Service
{% if with_auth %}
from ..core.auth import get_current_user
{% endif %}

router = APIRouter(prefix="/{{ model_lower }}s", tags=["{{ model_lower }}s"])
service = {{ model }}Service()

{% if with_auth %}
async def get_current_active_user():
    # Authentication dependency placeholder
    return {"user_id": "current-user"}

{% endif %}
{% if "create" in endpoints %}
@router.post("/", response_model={{ model }}Response)
{{ "async " if async_mode }}def create_{{ model_lower }}(
    {{ model_snake }}: {{ model }}Create,
    {% if with_auth %}current_user: dict = Depends(get_current_active_user){% endif %}
) -> {{ model }}Response:
    """Create a new {{ model_lower }}."""
    try:
        {{ "result = await " if async_mode }}{{ "result = " if not async_mode }}service.create_{{ model_lower }}({{ model_snake }})
        return {{ model }}Response.from_orm(result)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

{% endif %}
{% if "read" in endpoints %}
@router.get("/{{'{'}}{{ model_lower }}_id{{'}'}}", response_model={{ model }}Response)
{{ "async " if async_mode }}def get_{{ model_lower }}(
    {{ model_lower }}_id: UUID4,
    {% if with_auth %}current_user: dict = Depends(get_current_active_user){% endif %}
) -> {{ model }}Response:
    """Get {{ model_lower }} by ID."""
    {{ "result = await " if async_mode }}{{ "result = " if not async_mode }}service.get_{{ model_lower }}({{ model_lower }}_id)
    if not result:
        raise HTTPException(status_code=404, detail="{{ model }} not found")
    return {{ model }}Response.from_orm(result)

{% endif %}
{% if "list" in endpoints %}
@router.get("/", response_model={% if with_pagination %}PaginatedResponse[{{ model }}Response]{% else %}List[{{ model }}Response]{% endif %})
{{ "async " if async_mode }}def list_{{ model_lower }}s(
    {% if with_pagination %}page: int = 1,
    size: int = 10,
    {% endif %}{% if with_auth %}current_user: dict = Depends(get_current_active_user){% endif %}
) -> {% if with_pagination %}PaginatedResponse[{{ model }}Response]{% else %}List[{{ model }}Response]{% endif %}:
    """List all {{ model_lower }}s{% if with_pagination %} with pagination{% endif %}."""
    {% if with_pagination %}
    {{ "results, total = await " if async_mode }}{{ "results, total = " if not async_mode }}service.list_{{ model_lower }}s_paginated(page, size)
    return PaginatedResponse(
        items=[{{ model }}Response.from_orm(item) for item in results],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size
    )
    {% else %}
    {{ "results = await " if async_mode }}{{ "results = " if not async_mode }}service.list_{{ model_lower }}s()
    return [{{ model }}Response.from_orm(item) for item in results]
    {% endif %}

{% endif %}
{% if "update" in endpoints %}
@router.put("/{{'{'}}{{ model_lower }}_id{{'}'}}", response_model={{ model }}Response)
{{ "async " if async_mode }}def update_{{ model_lower }}(
    {{ model_lower }}_id: UUID4,
    {{ model_snake }}_update: {{ model }}Update,
    {% if with_auth %}current_user: dict = Depends(get_current_active_user){% endif %}
) -> {{ model }}Response:
    """Update {{ model_lower }} by ID."""
    {{ "result = await " if async_mode }}{{ "result = " if not async_mode }}service.update_{{ model_lower }}({{ model_lower }}_id, {{ model_snake }}_update)
    if not result:
        raise HTTPException(status_code=404, detail="{{ model }} not found")
    return {{ model }}Response.from_orm(result)

{% endif %}
{% if "delete" in endpoints %}
@router.delete("/{{'{'}}{{ model_lower }}_id{{'}'}}")
{{ "async " if async_mode }}def delete_{{ model_lower }}(
    {{ model_lower }}_id: UUID4,
    {% if with_auth %}current_user: dict = Depends(get_current_active_user){% endif %}
) -> Dict[str, str]:
    """Delete {{ model_lower }} by ID."""
    {{ "success = await " if async_mode }}{{ "success = " if not async_mode }}service.delete_{{ model_lower }}({{ model_lower }}_id)
    if not success:
        raise HTTPException(status_code=404, detail="{{ model }} not found")
    return {"message": "{{ model }} deleted successfully"}

{% endif %}
''')

        return template.render(
            model=model,
            model_snake=model_snake,
            model_lower=model_lower,
            endpoints=endpoints,
            async_mode=async_mode,
            with_auth=with_auth,
            with_pagination=with_pagination
        )

    def _generate_fastapi_schemas(self, model: str) -> str:
        """Generate Pydantic schemas for the model."""

        template = Template('''"""
{{ model }} Pydantic schemas for request/response validation.
"""
from datetime import datetime
from typing import Optional, List, TypeVar, Generic
from pydantic import BaseModel, UUID4, Field

T = TypeVar('T')


class {{ model }}Base(BaseModel):
    """Base {{ model }} schema with common fields."""
    name: str = Field(..., description="{{ model }} name", min_length=1, max_length=100)
    description: Optional[str] = Field(None, description="{{ model }} description", max_length=500)
    is_active: bool = Field(True, description="Whether the {{ model.lower() }} is active")


class {{ model }}Create({{ model }}Base):
    """Schema for creating a new {{ model }}."""
    pass


class {{ model }}Update(BaseModel):
    """Schema for updating an existing {{ model }}."""
    name: Optional[str] = Field(None, description="{{ model }} name", min_length=1, max_length=100)
    description: Optional[str] = Field(None, description="{{ model }} description", max_length=500)
    is_active: Optional[bool] = Field(None, description="Whether the {{ model.lower() }} is active")


class {{ model }}Response({{ model }}Base):
    """Schema for {{ model }} response."""
    id: UUID4 = Field(..., description="{{ model }} unique identifier")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response schema."""
    items: List[T] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")
''')

        return template.render(model=model)

    def _generate_fastapi_service(
        self,
        model: str,
        endpoints: List[str],
        async_mode: bool,
        with_pagination: bool
    ) -> str:
        """Generate service layer for business logic."""

        model_snake = self._to_snake_case(model)
        model_lower = model.lower()

        template = Template('''"""
{{ model }} service layer for business logic and data access.
"""
from typing import List, Optional, Tuple
from pydantic import UUID4
from sqlalchemy.orm import Session
{% if async_mode %}
from sqlalchemy.ext.asyncio import AsyncSession
{% endif %}

from .{{ model_snake }}_schemas import {{ model }}Create, {{ model }}Update
from ..models.{{ model_snake }} import {{ model }} as {{ model }}Model
from ..core.database import get_db_session


class {{ model }}Service:
    """Service class for {{ model }} business logic."""

    def __init__(self):
        pass

    {% if "create" in endpoints %}
    {{ "async " if async_mode }}def create_{{ model_lower }}(
        self,
        {{ model_snake }}_data: {{ model }}Create
    ) -> {{ model }}Model:
        """Create a new {{ model_lower }}."""
        {{ "async with get_db_session() as session:" if async_mode }}{{ "with get_db_session() as session:" if not async_mode }}
            {{ model_snake }} = {{ model }}Model(**{{ model_snake }}_data.dict())
            session.add({{ model_snake }})
            {{ "await session.commit()" if async_mode }}{{ "session.commit()" if not async_mode }}
            {{ "await session.refresh({{ model_snake }})" if async_mode }}{{ "session.refresh({{ model_snake }})" if not async_mode }}
            return {{ model_snake }}

    {% endif %}
    {% if "read" in endpoints %}
    {{ "async " if async_mode }}def get_{{ model_lower }}(
        self,
        {{ model_lower }}_id: UUID4
    ) -> Optional[{{ model }}Model]:
        """Get {{ model_lower }} by ID."""
        {{ "async with get_db_session() as session:" if async_mode }}{{ "with get_db_session() as session:" if not async_mode }}
            {{ "result = await session.get({{ model }}Model, {{ model_lower }}_id)" if async_mode }}{{ "result = session.get({{ model }}Model, {{ model_lower }}_id)" if not async_mode }}
            return result

    {% endif %}
    {% if "list" in endpoints %}
    {% if with_pagination %}
    {{ "async " if async_mode }}def list_{{ model_lower }}s_paginated(
        self,
        page: int = 1,
        size: int = 10
    ) -> Tuple[List[{{ model }}Model], int]:
        """List {{ model_lower }}s with pagination."""
        {{ "async with get_db_session() as session:" if async_mode }}{{ "with get_db_session() as session:" if not async_mode }}
            offset = (page - 1) * size

            # Get total count
            {% if async_mode %}
            from sqlalchemy import select, func
            total_result = await session.execute(select(func.count({{ model }}Model.id)))
            total = total_result.scalar_one()

            # Get paginated results
            result = await session.execute(
                select({{ model }}Model)
                .offset(offset)
                .limit(size)
                .order_by({{ model }}Model.created_at.desc())
            )
            items = result.scalars().all()
            {% else %}
            from sqlalchemy import func
            total = session.query(func.count({{ model }}Model.id)).scalar()

            items = (
                session.query({{ model }}Model)
                .offset(offset)
                .limit(size)
                .order_by({{ model }}Model.created_at.desc())
                .all()
            )
            {% endif %}

            return items, total
    {% else %}
    {{ "async " if async_mode }}def list_{{ model_lower }}s(self) -> List[{{ model }}Model]:
        """List all {{ model_lower }}s."""
        {{ "async with get_db_session() as session:" if async_mode }}{{ "with get_db_session() as session:" if not async_mode }}
            {% if async_mode %}
            from sqlalchemy import select
            result = await session.execute(
                select({{ model }}Model).order_by({{ model }}Model.created_at.desc())
            )
            return result.scalars().all()
            {% else %}
            return (
                session.query({{ model }}Model)
                .order_by({{ model }}Model.created_at.desc())
                .all()
            )
            {% endif %}
    {% endif %}

    {% endif %}
    {% if "update" in endpoints %}
    {{ "async " if async_mode }}def update_{{ model_lower }}(
        self,
        {{ model_lower }}_id: UUID4,
        {{ model_snake }}_update: {{ model }}Update
    ) -> Optional[{{ model }}Model]:
        """Update {{ model_lower }} by ID."""
        {{ "async with get_db_session() as session:" if async_mode }}{{ "with get_db_session() as session:" if not async_mode }}
            {% if async_mode %}
            result = await session.get({{ model }}Model, {{ model_lower }}_id)
            {% else %}
            result = session.get({{ model }}Model, {{ model_lower }}_id)
            {% endif %}

            if not result:
                return None

            # Update fields
            update_data = {{ model_snake }}_update.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(result, field, value)

            {{ "await session.commit()" if async_mode }}{{ "session.commit()" if not async_mode }}
            {{ "await session.refresh(result)" if async_mode }}{{ "session.refresh(result)" if not async_mode }}
            return result

    {% endif %}
    {% if "delete" in endpoints %}
    {{ "async " if async_mode }}def delete_{{ model_lower }}(
        self,
        {{ model_lower }}_id: UUID4
    ) -> bool:
        """Delete {{ model_lower }} by ID."""
        {{ "async with get_db_session() as session:" if async_mode }}{{ "with get_db_session() as session:" if not async_mode }}
            {% if async_mode %}
            result = await session.get({{ model }}Model, {{ model_lower }}_id)
            {% else %}
            result = session.get({{ model }}Model, {{ model_lower }}_id)
            {% endif %}

            if not result:
                return False

            {% if async_mode %}
            await session.delete(result)
            await session.commit()
            {% else %}
            session.delete(result)
            session.commit()
            {% endif %}
            return True

    {% endif %}
''')

        return template.render(
            model=model,
            model_snake=model_snake,
            model_lower=model_lower,
            endpoints=endpoints,
            async_mode=async_mode,
            with_pagination=with_pagination
        )

    def _generate_django_endpoints(
        self,
        model: str,
        endpoints: List[str],
        output_path: Path,
        with_auth: bool,
        with_pagination: bool
    ) -> List[str]:
        """Generate Django REST framework endpoints."""
        # Implementation for Django would go here
        return [f"django_{model.lower()}_views.py"]

    def _to_snake_case(self, name: str) -> str:
        """Convert CamelCase to snake_case."""
        result = []
        for i, c in enumerate(name):
            if c.isupper() and i > 0:
                result.append('_')
            result.append(c.lower())
        return ''.join(result)