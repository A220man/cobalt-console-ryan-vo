from typing import Optional
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.window import Window, WindowState, WindowCreate, WindowUpdate, WindowResponse, WindowListResponse, KeyboardState, TextInputInfo


class WindowService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_window(self, window_data: WindowCreate) -> WindowResponse:
        window = Window(**window_data.model_dump())
        self.session.add(window)
        await self.session.commit()
        await self.session.refresh(window)
        return WindowResponse.model_validate(window)

    async def get_window(self, window_id: str) -> Optional[WindowResponse]:
        result = await self.session.execute(select(Window).where(Window.window_id == window_id))
        window = result.scalar_one_or_none()
        return WindowResponse.model_validate(window) if window else None

    async def get_window_by_id(self, id: int) -> Optional[WindowResponse]:
        result = await self.session.execute(select(Window).where(Window.id == id))
        window = result.scalar_one_or_none()
        return WindowResponse.model_validate(window) if window else None

    async def list_windows(self, page: int = 1, page_size: int = 20) -> WindowListResponse:
        offset = (page - 1) * page_size
        total_result = await self.session.execute(select(func.count(Window.id)))
        total = total_result.scalar_one()

        result = await self.session.execute(
            select(Window).offset(offset).limit(page_size).order_by(Window.created_at.desc())
        )
        windows = [WindowResponse.model_validate(w) for w in result.scalars().all()]

        return WindowListResponse(
            windows=windows,
            total=total,
            page=page,
            page_size=page_size,
        )

    async def update_window(self, window_id: str, window_data: WindowUpdate) -> Optional[WindowResponse]:
        result = await self.session.execute(select(Window).where(Window.window_id == window_id))
        window = result.scalar_one_or_none()
        if not window:
            return None

        update_data = window_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(window, field, value)

        await self.session.commit()
        await self.session.refresh(window)
        return WindowResponse.model_validate(window)

    async def minimize_window(self, window_id: str) -> Optional[WindowResponse]:
        return await self.update_window(window_id, WindowUpdate(state=WindowState.MINIMIZED))

    async def maximize_window(self, window_id: str) -> Optional[WindowResponse]:
        return await self.update_window(window_id, WindowUpdate(state=WindowState.MAXIMIZED))

    async def hide_window(self, window_id: str) -> Optional[WindowResponse]:
        return await self.update_window(window_id, WindowUpdate(state=WindowState.HIDDEN))

    async def show_window(self, window_id: str) -> Optional[WindowResponse]:
        return await self.update_window(window_id, WindowUpdate(state=WindowState.VISIBLE))

    async def restore_window(self, window_id: str) -> Optional[WindowResponse]:
        """Restore window from minimized or maximized state to visible."""
        result = await self.session.execute(select(Window).where(Window.window_id == window_id))
        window = result.scalar_one_or_none()
        if not window:
            return None

        # Only restore from minimized or maximized states
        if window.state not in (WindowState.MINIMIZED, WindowState.MAXIMIZED):
            return None

        return await self.update_window(window_id, WindowUpdate(state=WindowState.VISIBLE))

    async def set_keyboard_status(self, window_id: str, input_id: str, is_focused: bool, keyboard_state: KeyboardState) -> TextInputInfo:
        """Set keyboard visibility state for a mobile text input."""
        result = await self.session.execute(
            select(TextInputInfo).where(
                and_(TextInputInfo.window_id == window_id, TextInputInfo.input_id == input_id)
            )
        )
        text_input = result.scalar_one_or_none()

        if text_input:
            text_input.is_focused = is_focused
            text_input.keyboard_state = keyboard_state
            text_input.last_updated = func.now()
        else:
            text_input = TextInputInfo(
                window_id=window_id,
                input_id=input_id,
                is_focused=is_focused,
                keyboard_state=keyboard_state,
            )
            self.session.add(text_input)

        await self.session.commit()
        await self.session.refresh(text_input)
        return text_input

    async def get_keyboard_status(self, window_id: str, input_id: str) -> Optional[TextInputInfo]:
        """Get keyboard visibility state for a mobile text input."""
        result = await self.session.execute(
            select(TextInputInfo).where(
                and_(TextInputInfo.window_id == window_id, TextInputInfo.input_id == input_id)
            )
        )
        return result.scalar_one_or_none()

    async def keyboard_status_lifecycle(self, window_id: str, input_id: str, is_focused: bool, keyboard_state: KeyboardState) -> TextInputInfo:
        """Full keyboard status lifecycle: set, get, update."""
        # Set initial state
        text_input = await self.set_keyboard_status(window_id, input_id, is_focused, keyboard_state)
        
        # Verify the set state
        fetched = await self.get_keyboard_status(window_id, input_id)
        assert fetched is not None
        assert fetched.is_focused == is_focused
        assert fetched.keyboard_state == keyboard_state
        
        # Determine the opposite state
        opposite_focused = not is_focused
        opposite_state = KeyboardState.HIDING if keyboard_state == KeyboardState.VISIBLE else KeyboardState.VISIBLE
        
        # Update the state
        text_input = await self.set_keyboard_status(window_id, input_id, opposite_focused, opposite_state)
        
        # Verify the updated state
        fetched = await self.get_keyboard_status(window_id, input_id)
        assert fetched is not None
        assert fetched.is_focused == opposite_focused
        assert fetched.keyboard_state == opposite_state
        
        return text_input


    async def delete_window(self, window_id: str) -> bool:
        result = await self.session.execute(select(Window).where(Window.window_id == window_id))
        window = result.scalar_one_or_none()
        if not window:
            return False

        await self.session.delete(window)
        await self.session.commit()
        return True

