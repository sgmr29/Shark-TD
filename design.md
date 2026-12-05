# Shark TD design

## Goal

Defend the harbor through 100 rounds. Sharks and other sea threats follow a
fixed route; catching them earns money, while each escape costs one health.

## Wave pacing

- The first ten waves have authored enemy mixes that teach the enemy tiers.
- The HUD previews the exact upcoming mix before the player starts a wave.
- Later waves introduce higher enemy types and increase the group size, capped
  to keep the battlefield readable.
- Every tenth round adds a named boss with a large health bar, bonus reward,
  and periodic **Tidal Surge** speed burst.
- Special enemies add distinct challenges: **Swift** enemies move faster,
  **Armored** enemies take reduced damage, and **Splitter** enemies release two
  smaller enemies when caught. Their names appear in wave previews and above
  their health bars.
- A new best round unlocks maps 5-8 at rounds 10, 20, 30, and 40.

## Tower roles

- **Net Tower:** affordable, quick shots that briefly slow a target.
- **Trap Tower:** short-range, heavy attacks with splash damage.
- **Lighthouse:** long-range instant shots with bonus damage against ships.
- **Trident Cannon:** expensive, high-damage shots that splash nearby enemies.
- Every tower can choose a **Power** path for stronger hits or a **Rapid** path
  for faster firing.

## Harbor Dock

- The title screen's **Visit the Dock** button opens a workshop and collection
  screen before a run.
- Compare tower costs, stats, roles, and upgrade paths; review saved catches,
  achievements, and map unlocks.
- The Dock is informational and does not change run balance.

## Player feedback and controls

- Show tower range during placement, mark valid/invalid locations, and allow
  placement to be cancelled with Escape or right-click.
- Animate water and enemy movement; recoil and impact splashes make attacks
  readable, while bubbles and distinct sounds celebrate catches and boss wins.
- Use floating catch, reward, upgrade, and escape feedback.
- The tutorial advances as the player completes its steps.
- **P** pauses, **M** mutes, and **F11** toggles fullscreen. Rendering and mouse
  input use the same fixed logical canvas so the controls remain aligned.
- A speed control switches between 1x, 2x, and 3x; number keys **1-3** set it
  directly.

## Progress

The Python edition persists best round, catch totals, achievement unlocks, and
daily catches in `save.json`. The browser edition stores the same progress in
browser local storage. Achievements accumulate across sessions; daily catch
progress resets on a new calendar day.
