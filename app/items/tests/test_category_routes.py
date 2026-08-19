from unittest.mock import AsyncMock, Mock

import pytest
from httpx import ASGITransport, AsyncClient

from app.base.exceptions import NotFoundException
from app.items.models import Category
from app.items.services.category import CategoryService, get_category_service
from app.main import create_app


@pytest.fixture
def mock_category_service():
    service = Mock(spec=CategoryService)
    service.list_categories = AsyncMock(return_value=([], 0))
    service.get_category = AsyncMock()
    service.create_category = AsyncMock()
    service.update_category = AsyncMock()
    service.delete_category = AsyncMock()
    return service


@pytest.fixture
async def category_client(mock_category_service):
    app = create_app()
    app.dependency_overrides[get_category_service] = lambda: mock_category_service
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_list_categories(category_client, mock_category_service):
    mock_category_service.list_categories.return_value = (
        [Category(id=1, name="Electronics")],
        1,
    )
    response = await category_client.get("/categories")
    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 1
    assert body["data"] == [{"id": 1, "name": "Electronics"}]


@pytest.mark.anyio
async def test_get_category(category_client, mock_category_service):
    mock_category_service.get_category.return_value = Category(id=1, name="Electronics")
    response = await category_client.get("/categories/1")
    assert response.status_code == 200
    assert response.json() == {"id": 1, "name": "Electronics"}


@pytest.mark.anyio
async def test_get_category_not_found(category_client, mock_category_service):
    mock_category_service.get_category.side_effect = NotFoundException(
        "Category with ID 1 not found"
    )
    response = await category_client.get("/categories/1")
    assert response.status_code == 404
    assert response.json()["type"] == "not_found_error"


@pytest.mark.anyio
async def test_create_category(category_client, mock_category_service):
    mock_category_service.create_category.return_value = Category(
        id=1, name="Electronics"
    )
    response = await category_client.post("/categories", json={"name": "Electronics"})
    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "Electronics"}


@pytest.mark.anyio
async def test_update_category(category_client, mock_category_service):
    mock_category_service.update_category.return_value = Category(id=1, name="Updated")
    response = await category_client.patch("/categories/1", json={"name": "Updated"})
    assert response.status_code == 200
    assert response.json() == {"id": 1, "name": "Updated"}


@pytest.mark.anyio
async def test_delete_category(category_client, mock_category_service):
    response = await category_client.delete("/categories/1")
    assert response.status_code == 204
    mock_category_service.delete_category.assert_awaited_once_with(1)
