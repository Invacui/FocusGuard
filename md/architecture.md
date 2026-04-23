# FocusGuard Architecture

## Core Design

FocusGuard uses a shared Python policy engine and separates platform-specific service operations into `os_adapters`.

## Data Flow

1. Engine reads blocked apps/sites/schedules from SQLite.
2. Scheduler decides whether current time is allowed.
3. If not allowed:
   - process blocker kills blocked processes
   - hosts blocker applies managed domain redirects
4. Events are logged to SQLite for audit and UI visibility.

## UI Integration

The PySide6 UI edits blocked rules and schedules through repository methods and shows recent logs.

## UI Experience

- First launch shows a welcome flow ("Welcome to FGuard") with slides and action buttons.
- Primary dashboard tabs: Block Apps, Block Websites, Block Keywords, Logs.
- Apps tab supports:
  - manual process entry
  - picking from running Task Manager process list
  - selecting executable files to derive process names
- Sites and keywords tabs provide prefilled category presets:
  - Mature Content
  - Gaming
  - Movies & Streaming
  - Social Media
