# Visual QA (2026-12-22)
`npm run build && python3 test/visual.py` renders home, claim form, passport, approved claim and pending claim with **mocked** RPC data at 375, 390, 768, 1440 and 1920 px (`artifacts/screenshots/`). Needs Python Playwright and Pillow.

Automated: no horizontal overflow or console errors. Viewed by eye: 375 and 1440 only.

Fixed: no message when no wallet exists; headline widow; tall badge cards; unstructured claim detail; small touch targets.

Not covered: live Studionet data, wallet connection, rejected, error and challenge states.
