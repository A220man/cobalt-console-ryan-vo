import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.core.database import get_session
from app.core.auth import get_current_user
from app.tests.test_auth import get_test_user, TEST_TOKEN
from app.models.window import Window, WindowState, Base, WindowCreate
from app.services.window_service import WindowService


@pytest.fixture(scope="function")
def test_engine():
    """Create a fresh in-memory SQLite database for each test."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )
    # Initialize schema synchronously
    import asyncio
    async def init():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    asyncio.run(init())
    return engine


@pytest.fixture(scope="function")
async def test_session(test_engine):
    """Create a fresh session for each test."""
    async_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session
    await test_engine.dispose()


@pytest.fixture(scope="function")
def client(test_engine):
    """Create a test client with overridden database dependency."""
    async def override_get_session():
        async_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session() as session:
            yield session
    
    app = create_app()
    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_current_user] = get_test_user
    
    transport = ASGITransport(app=app)
    client = AsyncClient(transport=transport, base_url="http://test")
    client.headers.update({"Authorization": f"Bearer {TEST_TOKEN}"})
    return client


@pytest.fixture(scope="function")
def window_service(test_engine):
    """Create a WindowService with a fresh session."""
    async_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    session = async_session()
    return WindowService(session)


class TestWindowAPI:
    @pytest.mark.asyncio
    async def test_create_window(self, client: AsyncClient):
        response = await client.post("/api/v1/windows", json={"window_id": "test-window-create", "title": "Test Window"})
        assert response.status_code == 201
        data = response.json()
        assert data["window_id"] == "test-window-create"
        assert data["title"] == "Test Window"
        assert data["state"] == "visible"

    @pytest.mark.asyncio
    async def test_create_duplicate_window_fails(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "dup", "title": "First"})
        response = await client.post("/api/v1/windows", json={"window_id": "dup", "title": "Second"})
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_list_windows(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "list-1", "title": "List 1"})
        await client.post("/api/v1/windows", json={"window_id": "list-2", "title": "List 2"})
        response = await client.get("/api/v1/windows")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2
        assert len(data["windows"]) >= 2

    @pytest.mark.asyncio
    async def test_get_window(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "get-1", "title": "Get Me"})
        response = await client.get("/api/v1/windows/get-1")
        assert response.status_code == 200
        data = response.json()
        assert data["window_id"] == "get-1"

    @pytest.mark.asyncio
    async def test_get_nonexistent_window(self, client: AsyncClient):
        response = await client.get("/api/v1/windows/nonexistent")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_window(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "update-1", "title": "Original"})
        response = await client.patch("/api/v1/windows/update-1", json={"title": "Updated"})
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated"

    @pytest.mark.asyncio
    async def test_hide_window(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "hide-1", "title": "To Hide"})
        response = await client.post("/api/v1/windows/hide-1/hide")
        assert response.status_code == 200
        data = response.json()
        assert data["state"] == "hidden"

    @pytest.mark.asyncio
    async def test_show_window(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "show-1", "title": "To Show"})
        await client.post("/api/v1/windows/show-1/hide")
        response = await client.post("/api/v1/windows/show-1/show")
        assert response.status_code == 200
        data = response.json()
        assert data["state"] == "visible"
    @pytest.mark.asyncio
    async def test_minimize_window(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "min-1", "title": "To Minimize"})
        response = await client.post("/api/v1/windows/min-1/minimize")
        assert response.status_code == 200
        data = response.json()
        assert data["state"] == "minimized"

    @pytest.mark.asyncio
    async def test_maximize_window(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "max-1", "title": "To Maximize"})
        response = await client.post("/api/v1/windows/max-1/maximize")
        assert response.status_code == 200
        data = response.json()
        assert data["state"] == "maximized"

    @pytest.mark.asyncio
    async def test_state_transitions(self, client: AsyncClient):
        """Test full state machine: visible -> minimized -> maximized -> visible"""
        await client.post("/api/v1/windows", json={"window_id": "trans-1", "title": "Transitions"})
        
        # visible -> minimized
        resp = await client.post("/api/v1/windows/trans-1/minimize")
        assert resp.status_code == 200
        assert resp.json()["state"] == "minimized"
        
        # minimized -> maximized
        resp = await client.post("/api/v1/windows/trans-1/maximize")
        assert resp.status_code == 200
        assert resp.json()["state"] == "maximized"
        
        # maximized -> visible (restore)
        resp = await client.post("/api/v1/windows/trans-1/show")
        assert resp.status_code == 200
        assert resp.json()["state"] == "visible"
        
        # visible -> hidden
        resp = await client.post("/api/v1/windows/trans-1/hide")
        assert resp.status_code == 200
        assert resp.json()["state"] == "hidden"
        
        # hidden -> visible
        resp = await client.post("/api/v1/windows/trans-1/show")
        assert resp.status_code == 200
        assert resp.json()["state"] == "visible"

    @pytest.mark.asyncio
    async def test_delete_window(self, client: AsyncClient):
        await client.post("/api/v1/windows", json={"window_id": "del-1", "title": "To Delete"})
        response = await client.delete("/api/v1/windows/del-1")
        assert response.status_code == 204
        get_response = await client.get("/api/v1/windows/del-1")
        assert get_response.status_code == 404
class TestWindowService:
    @pytest.mark.asyncio
    async def test_create_and_get(self, window_service: WindowService):
        window = await window_service.create_window(WindowCreate(
            window_id="svc-1", title="Service Window"
        ))
        assert window.window_id == "svc-1"
        assert window.title == "Service Window"
        
        fetched = await window_service.get_window("svc-1")
        assert fetched is not None
        assert fetched.window_id == "svc-1"

    @pytest.mark.asyncio
    async def test_hide_show_service(self, window_service: WindowService):
        await window_service.create_window(WindowCreate(
            window_id="svc-2", title="Hide Show"
        ))
        hidden = await window_service.hide_window("svc-2")
        assert hidden is not None
        assert hidden.state == WindowState.HIDDEN
        
        shown = await window_service.show_window("svc-2")
        assert shown is not None
        assert shown.state == WindowState.VISIBLE

    @pytest.mark.asyncio
    async def test_minimize_maximize_service(self, window_service: WindowService):
        await window_service.create_window(WindowCreate(
            window_id="svc-3", title="Minimize Maximize"
        ))
        minimized = await window_service.minimize_window("svc-3")
        assert minimized is not None
        assert minimized.state == WindowState.MINIMIZED

        maximized = await window_service.maximize_window("svc-3")
        assert maximized is not None
        assert maximized.state == WindowState.MAXIMIZED

        shown = await window_service.show_window("svc-3")
        assert shown is not None
        assert shown.state == WindowState.VISIBLE
    @pytest.mark.asyncio
    async def test_restore_service(self, window_service: WindowService):
        # Create and minimize, then restore
        await window_service.create_window(WindowCreate(window_id="svc-rest-1", title="Restore SVC"))
        minimized = await window_service.minimize_window("svc-rest-1")
        assert minimized is not None
        assert minimized.state == WindowState.MINIMIZED
        restored = await window_service.restore_window("svc-rest-1")
        assert restored is not None
        assert restored.state == WindowState.VISIBLE

        # Create and maximize, then restore
        await window_service.create_window(WindowCreate(window_id="svc-rest-2", title="Restore Max SVC"))
        maximized = await window_service.maximize_window("svc-rest-2")
        assert maximized is not None
        assert maximized.state == WindowState.MAXIMIZED
        restored = await window_service.restore_window("svc-rest-2")
        assert restored is not None
        assert restored.state == WindowState.VISIBLE

        # Create and hide, then restore (should return None)
        await window_service.create_window(WindowCreate(window_id="svc-rest-3", title="Hidden Restore SVC"))
        await window_service.hide_window("svc-rest-3")
        restored = await window_service.restore_window("svc-rest-3")
        assert restored is None


@pytest.mark.asyncio
async def test_set_keyboard_status(client: AsyncClient):
    """Test setting keyboard visibility state for mobile text input handling."""
    await client.post("/api/v1/windows", json={"window_id": "kb-1", "title": "Keyboard Test"})
    
    # Set keyboard status - showing
    response = await client.post(
        "/api/v1/windows/kb-1/keyboard/status",
        json={"input_id": "text-input-1", "is_focused": True, "keyboard_state": "showing"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["input_id"] == "text-input-1"
    assert data["is_focused"] == True
    assert data["keyboard_state"] == "showing"


@pytest.mark.asyncio
async def test_get_keyboard_status(client: AsyncClient):
    """Test getting keyboard visibility state for mobile text input handling."""
    await client.post("/api/v1/windows", json={"window_id": "kb-2", "title": "Keyboard Test"})
    
    # Get keyboard status when no text input exists
    response = await client.get(
        "/api/v1/windows/kb-2/keyboard/status",
        params={"input_id": "nonexistent-input"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["input_id"] == "nonexistent-input"
    assert data["is_focused"] == False
    assert data["keyboard_state"] == "unknown"


@pytest.mark.asyncio
async def test_keyboard_status_full_lifecycle(client: AsyncClient):
    """Test full keyboard status lifecycle: set, get, update."""
    await client.post("/api/v1/windows", json={"window_id": "kb-3", "title": "Keyboard Lifecycle"})
    
    # Set initial state
    await client.post(
        "/api/v1/windows/kb-3/keyboard/status",
        json={"input_id": "input-a", "is_focused": True, "keyboard_state": "visible"}
    )
    
    # Verify the set state
    response = await client.get(
        "/api/v1/windows/kb-3/keyboard/status",
        params={"input_id": "input-a"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_focused"] == True
    assert data["keyboard_state"] == "visible"
    
    # Update the state
    await client.post(
        "/api/v1/windows/kb-3/keyboard/status",
        json={"input_id": "input-a", "is_focused": False, "keyboard_state": "hiding"}
    )
    
    # Verify the updated state
    response = await client.get(
        "/api/v1/windows/kb-3/keyboard/status",
        params={"input_id": "input-a"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_focused"] == False
    assert data["keyboard_state"] == "hiding"

@pytest.mark.asyncio
async def test_focus_text_input(client: AsyncClient):
    """Test focusing on a text input to trigger soft keyboard on mobile devices."""
    await client.post("/api/v1/windows", json={"window_id": "kb-focus", "title": "Focus Test"})
    
    # Focus text input - this triggers the soft keyboard on mobile
    response = await client.post(
        "/api/v1/windows/kb-focus/keyboard/focus",
        json={"input_id": "focus-input-1"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["input_id"] == "focus-input-1"
    assert data["is_focused"] == True
    assert data["keyboard_state"] == "showing"
