# Light and dark theme

Owner's choice: follow the device until the person chooses; light uses the brand cream and ink.

1. `frontend/src/lib/theme.ts`: the one rule. A stored choice wins, else the device. A script in `layout.tsx` applies it before the first paint and keeps following the device and other tabs.
2. `components/ThemeToggle.tsx` in the app header, the public pages' bar and the sign-in screen.
3. `globals.css`: one `:root[data-theme="light"]` token block, then only the places that assume dark (top match card, composer, line art, mascot, public-page bands). No component takes a colour of its own.
4. Check: unit tests, existing checks, screenshots of each screen in both themes.
