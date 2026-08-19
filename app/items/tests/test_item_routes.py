from unittest.mock import AsyncMock, Mock

import pytest
from httpx import ASGITransport, AsyncClient

from app.base.exceptions import NotFoundException
from app.items.models import Category, Item
from app.items.services.category import get_category_service
from app.items.services.item import ItemService, get_item_service
from app.main import create_app


def make_item(item_id: int, name: str, category_id: int, category_name: str) -> Item:
    item = Item(id=item_id, name=name, category_id=category_id)
    item.category = Category(id=category_id, name=category_name)
    return item


@pytest.fixture
def mock_item_service():
    service = Mock(spec=ItemService)
    service.list_items = AsyncMock(return_value=([], 0))
    service.list_items_by_category = AsyncMock(return_value=([], 0))
    service.get_item = AsyncMock()
    service.create_item = AsyncMock()
    service.update_item = AsyncMock()
    service.delete_item = AsyncMock()
    return service


@pytest.fixture
async def item_client(mock_item_service):
    app = create_app()
    app.dependency_overrides[get_item_service] = lambda: mock_item_service
    # list_category_items lives on the category router but is served by ItemService
    app.dependency_overrides[get_category_service] = lambda: Mock()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_list_items(item_client, mock_item_service):
    mock_item_service.list_items.return_value = (
        [make_item(1, "Widget", 1, "Electronics")],
        1,
    )
    response = await item_client.get("/items")
    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 1
    assert body["data"] == [
        {"id": 1, "name": "Widget", "category": {"id": 1, "name": "Electronics"}}
    ]


@pytest.mark.anyio
async def test_get_item(item_client, mock_item_service):
    mock_item_service.get_item.return_value = make_item(1, "Widget", 1, "Electronics")
    response = await item_client.get("/items/1")
    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "name": "Widget",
        "category": {"id": 1, "name": "Electronics"},
    }


@pytest.mark.anyio
async def test_get_item_not_found(item_client, mock_item_service):
    mock_item_service.get_item.side_effect = NotFoundException(
        "Item with ID 1 not found"
    )
    response = await item_client.get("/items/1")
    assert response.status_code == 404
    assert response.json()["type"] == "not_found_error"


@pytest.mark.anyio
async def test_create_item(item_client, mock_item_service):
    mock_item_service.create_item.return_value = make_item(
        1, "Widget", 1, "Electronics"
    )
    response = await item_client.post(
        "/items", json={"name": "Widget", "category_id": 1}
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Widget",
        "category": {"id": 1, "name": "Electronics"},
    }


@pytest.mark.anyio
async def test_update_item(item_client, mock_item_service):
    mock_item_service.update_item.return_value = make_item(
        1, "Updated", 1, "Electronics"
    )
    response = await item_client.patch("/items/1", json={"name": "Updated"})
    assert response.status_code == 200
    assert response.json()["name"] == "Updated"


@pytest.mark.anyio
async def test_delete_item(item_client, mock_item_service):
    response = await item_client.delete("/items/1")
    assert response.status_code == 204
    mock_item_service.delete_item.assert_awaited_once_with(1)


@pytest.mark.anyio
async def test_list_items_by_category(item_client, mock_item_service):
    mock_item_service.list_items_by_category.return_value = (
        [make_item(1, "Widget", 1, "Electronics")],
        1,
    )
    response = await item_client.get("/categories/1/items")
    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 1
    assert body["data"][0]["category"]["id"] == 1


@pytest.mark.anyio
async def test_list_items_by_category_not_found(item_client, mock_item_service):
    mock_item_service.list_items_by_category.side_effect = NotFoundException(
        "Category with ID 1 not found"
    )
    response = await item_client.get("/categories/1/items")
    assert response.status_code == 404
    assert response.json()["type"] == "not_found_error"
