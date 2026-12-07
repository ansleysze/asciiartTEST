Create a **beautiful animated 3D ASCII flower bouquet in Python** that runs in the terminal.

### Visual Design

Create a colorful, romantic flower bouquet consisting of:

- 🌸 Lilies with orange petals and yellow centers, 6 narrow reflexing petals with visible gaps between them and arching stamens.
- 🌷 Tulips in pink, white, and yellow — closed egg-shaped cup with 3 outer + 3 inner petals.
- 🌿 Green stems and leaves.
- Tiny baby's breath flowers scattered throughout.
- Decorative wrapping paper around the bouquet, with a large letter **E** on the front.

### Animation

- Render the bouquet entirely using ASCII characters and letters/numbers as texture.
- Implement a rotating 3D effect so the bouquet slowly spins around its vertical axis.
- Use perspective projection to give the flowers depth.
- Animate floating pink hearts and small white sparkles around the bouquet.
- Keep the animation smooth and continuous.
- Glitch/grow intro: bouquet materialises from random characters on startup.
- Add a small romantic message underneath: "for you ♥".

### Terminal Rendering

- Use Python with no external dependencies.
- Use ANSI 256-color escape sequences for terminal colors.
- Use a dark terminal background aesthetic.
- Colors: orange, yellow, pink, white, green, red accents.
- Diff rendering: only redraw cells that changed each frame to minimise flicker.
- Automatically adapt to terminal dimensions.
- Keep the bouquet centered and slightly lower so it fits the terminal.

### Technical Requirements

- Use mathematical 3D coordinates and Y-axis rotation matrix for the bouquet.
- Pre-cache ANSI color strings at startup for zero per-frame allocation.
- Store scene points as tuples for fast iteration.
- Z-sort all points far-to-near each frame for correct depth ordering.
- Pre-cache cos/sin per frame to avoid redundant trig calls.
- Maintain 24 FPS with a consistent frame timer.
- Support Windows CMD, PowerShell, and Windows Terminal.
- Reset cursor and show cursor on exit.

### Current File
`bouquet.py` — single runnable script, no installs needed.
Run with: `python bouquet.py`
Press Ctrl+C to exit.
