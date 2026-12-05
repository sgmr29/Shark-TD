# Shark TD

A cartoony tower-defense game with a Python/pygame-ce edition and a browser
edition. Defend the harbor through 100 increasingly varied, previewable waves,
including a named boss encounter every ten rounds.

## Browser version

- Open `index.html` in a modern web browser to play; the browser edition has no
  package installation step.
- If the browser restricts local-file saves, run `python -m http.server 8000`
  from this folder and open `http://localhost:8000`.
- Browser progress is saved in that browser's local storage and is separate
  from the Python edition's `save.json`.

## Requirements

- Python 3.10 or newer
- pygame-ce

## Run

```powershell
cd C:\GitRepos\theo2
py -m pip install -r requirements.txt
py main.py
```

## Play

- Click **Play** on the title screen.
- Visit the **Dock** to review tower roles and upgrade paths, your catches,
  achievements, and map unlocks. The Dock is a collection/workshop screen and
  does not change run balance.
- Buy a tower from the shop, then click an open part of the map.
- The HUD previews the exact contents of the next wave. Click **Start Round**
  when you're ready.
- Every tenth round begins with a named giant shark. Watch for its **Tidal
  Surge** speed burst and large boss health bar.
- Watch for **Swift** enemies that move faster, **Armored** enemies that resist
  damage, and **Splitter** enemies that release two smaller enemies when caught.
  Special enemies are identified in the wave preview and above their health bar.
- Animated water, swimming enemy details, tower recoil, impact splashes, and
  catch bursts make combat easier to read.
- Place towers near the route: net towers slow enemies, trap towers deal splash
  damage, lighthouses specialize in ships, and trident cannons hit groups.
- Click a placed tower to view stats, choose its **Power** or **Rapid** upgrade
  path, and upgrade it.
- Each shark that reaches the ocean loses one health.
- Early waves are hand-designed; later waves introduce progressively stronger
  enemy types. Earn map unlocks by reaching new best rounds.
- Use **P** to pause, **M** to mute, **F11** to toggle fullscreen, and
  **Escape** or right-click to cancel tower placement.
- Change game speed with the shop's **Speed** button or press **1**, **2**, or
  **3** for 1x, 2x, or 3x.
- Catch totals, achievements, daily catches, and your best round are saved in
  `save.json`.
