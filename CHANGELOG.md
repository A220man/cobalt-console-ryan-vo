# Changelog

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

### Touch Support
- Added test: `test_focus_text_input` for keyboard focus endpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.1 — touch support for mobile text inputs

### Added
- Keyboard state tracking for mobile text input handling
  - `POST /windows/{window_id}/keyboard/status` endpoint for setting keyboard visibility
  - `GET /windows/{window_id}/keyboard/status` endpoint for getting keyboard status
  - `TextInputInfo` model for persistent keyboard state in SQLite
  - `WindowService.set_keyboard_status()`, `get_keyboard_status()`, `keyboard_status_lifecycle()` methods
  - Three new tests: `test_set_keyboard_status`, `test_get_keyboard_status`, `test_keyboard_status_full_lifecycle`

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Added
- Window minimize/maximize API endpoints (`POST /windows/{id}/minimize`, `POST /windows/{id}/maximize`)
- WindowService minimize/maximize methods
- Frontend API client minimize/maximize methods
- WindowControls component with full state machine (visible, minimized, maximized, hidden)
- State-specific badge styling for all four window states
- Backend tests for minimize/maximize endpoints and state transitions
- Service tests for minimize/maximize operations

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-10-22

### Added
- FastAPI backend with health and window management endpoints
- React + TypeScript + Vite frontend with Dashboard UI
- Window hide/show API addressing GPUI Kit issue #3008
- Keycloak OIDC realm configuration with admin/operator/analyst roles
- Docker Compose with backend, frontend, and Keycloak services
- CI pipeline with backend tests, frontend typecheck/build/test, Docker builds
- Portfolio.json manifest for portfolio tracking
- Backend JWT validation middleware with Keycloak JWKS
- Protected API endpoints with Bearer token authentication
- Role-based access control (admin, operator, analyst)
- Auth endpoints: /me, /logout, /admin-only
- Test authentication override for integration testing

### Infrastructure
- SQLite persistent storage with SQLAlchemy async
- Pytest test suite with 13 backend tests
- Vitest frontend tests with React Testing Library
- Nginx reverse proxy for production frontend serving
- Health checks for all Docker services