"""Shark TD - a cartoony tower-defense game built with pygame-ce."""

import math
import random
import sys
import os
import struct
import wave
import json
from datetime import date

import pygame


# Window and layout.
WIDTH, HEIGHT = 1280, 720
PLAY_WIDTH = 1000
TOP_HEIGHT = 72
SHOP_X = 1000
FPS = 60

# Colors.
SKY = (153, 224, 255)
OCEAN = (45, 171, 209)
WATER_DARK = (30, 137, 177)
SAND = (246, 218, 157)
PATH = (242, 190, 111)
WHITE = (255, 255, 255)
INK = (24, 50, 78)
RED = (225, 76, 76)
GREEN = (82, 190, 112)
GOLD = (255, 202, 68)
SHOP = (35, 62, 92)
BUTTON = (57, 166, 126)
BUTTON_DARK = (37, 118, 91)
BOSS_NAMES = (
    "The Great White",
    "Maw of the Deep",
    "Dreadfin",
    "Abyssal King",
    "Leviathan",
)
SPEEDY_ENEMY_TYPES = frozenset({5, 35, 55, 75, 95})
ARMORED_ENEMY_TYPES = frozenset({15, 25, 45, 65, 85})
SPLITTER_ENEMY_TYPES = frozenset({26, 36, 46, 66, 86, 96})


class Shark:
    """An enemy on the route: types 1-5 are sharks, 6-10 are octopuses, 11-25 are ships."""

    def __init__(
        self, enemy_type: int, route, is_boss=False, boss_name="",
        is_split_child=False,
    ):
        self.type = enemy_type
        self.is_boss = is_boss
        self.boss_name = boss_name
        self.is_split_child = is_split_child
        self.is_octopus = 6 <= enemy_type <= 10
        self.is_ship = 11 <= enemy_type <= 25
        self.is_sea_monster = 26 <= enemy_type <= 49
        self.is_titanic = enemy_type >= 50
        self.is_speedy = (
            not is_boss and not is_split_child
            and enemy_type in SPEEDY_ENEMY_TYPES
        )
        self.is_armored = (
            not is_boss and not is_split_child
            and enemy_type in ARMORED_ENEMY_TYPES
        )
        self.is_splitter = (
            not is_boss and not is_split_child
            and enemy_type in SPLITTER_ENEMY_TYPES
        )
        boss_health_multiplier = 6 if is_boss else 1
        self.max_health = (14 * enemy_type + 12) * boss_health_multiplier
        self.health = self.max_health
        self.speed = min(48 + enemy_type * 3, 150)
        if self.is_speedy:
            self.speed = min(self.speed * 1.45, 180)
        self.reward = 5 * enemy_type * (3 if is_boss else 1)
        self.route = route
        self.route_index = 0
        self.x, self.y = route[0]
        self.visual_scale = 0.65 if is_split_child else 1.0
        self.slow_timer = 0.0
        self.boss_surge_cooldown = 3.0
        self.boss_surge_timer = 0.0
        self.boss_surging = False

    def take_damage(self, damage):
        """Apply damage after the armored enemy's resistance."""
        self.health -= damage * (0.65 if self.is_armored else 1.0)

    def split_children(self):
        """Create two small, non-splitting enemies when a splitter is caught."""
        if not self.is_splitter:
            return []

        children = []
        for offset in (-10, 10):
            child = Shark(self.type, self.route, is_split_child=True)
            child.x = self.x + offset
            child.y = self.y + offset // 2
            child.route_index = self.route_index
            child.max_health = max(1, int(self.max_health * 0.25))
            child.health = child.max_health
            child.speed = self.speed
            child.reward = max(1, int(self.reward * 0.1))
            children.append(child)
        return children

    def update(self, dt: float):
        """Move toward the next route point, then remove the shark at the end."""
        if self.route_index >= len(self.route) - 1:
            return True

        target_x, target_y = self.route[self.route_index + 1]
        dx, dy = target_x - self.x, target_y - self.y
        distance = math.hypot(dx, dy)

        if distance < 2:
            self.route_index += 1
            if self.route_index >= len(self.route) - 1:
                return True
            return False

        self.slow_timer = max(0.0, self.slow_timer - dt)
        if self.is_boss:
            if self.boss_surge_timer > 0:
                self.boss_surge_timer = max(0.0, self.boss_surge_timer - dt)
            else:
                self.boss_surge_cooldown -= dt
                if self.boss_surge_cooldown <= 0:
                    self.boss_surge_timer = 1.2
                    self.boss_surge_cooldown = 5.0
            self.boss_surging = self.boss_surge_timer > 0
        surge_multiplier = 1.7 if self.boss_surging else 1.0
        slow_multiplier = 0.65 if self.slow_timer > 0 else 1.0
        speed = self.speed * slow_multiplier * surge_multiplier
        step = speed * dt
        if step >= distance:
            self.x, self.y = target_x, target_y
            self.route_index += 1
        else:
            self.x += dx / distance * step
            self.y += dy / distance * step
        return False

    def draw(self, surface, animation_time=0.0):
        """Draw a simple, colorful shark or octopus with a health bar."""
        size = (42 + min(self.type // 5, 20) if self.is_boss
                else 24 + self.type)
        size = int(size * self.visual_scale)
        tail_wag = math.sin(animation_time * 12 + self.x * 0.08) * 5

        if self.is_boss:
            pygame.draw.ellipse(
                surface, (55, 75, 120),
                pygame.Rect(int(self.x - size), int(self.y - size // 2),
                            size * 2, size),
            )
            pygame.draw.polygon(surface, (40, 58, 100), [
                (int(self.x - size + 8), int(self.y)),
                (int(self.x - size - 28), int(self.y - 22 + tail_wag)),
                (int(self.x - size - 25), int(self.y + 24 - tail_wag)),
            ])
            pygame.draw.polygon(surface, (40, 58, 100), [
                (int(self.x - 12), int(self.y - size // 2 + 5)),
                (int(self.x + 2), int(self.y - size - 12)),
                (int(self.x + 18), int(self.y - size // 2 + 8)),
            ])
            pygame.draw.circle(surface, WHITE, (int(self.x + 19), int(self.y - 10)), 7)
            pygame.draw.circle(surface, INK, (int(self.x + 21), int(self.y - 10)), 3)
            pygame.draw.arc(
                surface, WHITE,
                pygame.Rect(int(self.x + 12), int(self.y + 1), 32, 18),
                3.6, 5.9, 3,
            )
            if self.boss_surging:
                pygame.draw.circle(surface, GOLD,
                                   (int(self.x), int(self.y)), size + 10, 4)
        elif self.is_ship:
            ship_size = int((24 + min(self.type - 10, 15)) * self.visual_scale)
            hull_color = (170, 92, 55) if self.type < 18 else (135, 70, 45)
            pygame.draw.polygon(surface, hull_color, [
                (int(self.x - ship_size), int(self.y)),
                (int(self.x + ship_size), int(self.y)),
                (int(self.x + ship_size - 8), int(self.y + 18)),
                (int(self.x - ship_size + 8), int(self.y + 18)),
            ])
            pygame.draw.rect(surface, (232, 210, 170),
                             (int(self.x - ship_size // 2), int(self.y - 28),
                              ship_size, 28), border_radius=4)
            pygame.draw.rect(surface, (85, 55, 40),
                             (int(self.x - 4), int(self.y - 43), 8, 15))
            pygame.draw.line(surface, (245, 245, 220),
                             (int(self.x), int(self.y - 43)),
                             (int(self.x), int(self.y - 65)), 3)
            pygame.draw.polygon(surface, (250, 250, 235), [
                (int(self.x), int(self.y - 62)),
                (int(self.x + 28), int(self.y - 48)),
                (int(self.x), int(self.y - 43)),
            ])
        elif self.is_octopus:
            octopus_color = (155, 80, 190)
            dark_octopus = (110, 55, 145)
            pygame.draw.circle(surface, octopus_color, (int(self.x), int(self.y)), size)
            for offset in (-24, -16, -8, 0, 8, 16, 24):
                start_x = int(self.x + offset)
                sway = math.sin(animation_time * 8 + offset * 0.15) * 5
                end_x = int(start_x + offset // 3 + sway)
                pygame.draw.line(surface, dark_octopus,
                                 (start_x, int(self.y + size - 5)),
                                 (end_x, int(self.y + size + 12 + sway)), 7)
            pygame.draw.circle(surface, WHITE, (int(self.x - 9), int(self.y - 7)), 5)
            pygame.draw.circle(surface, WHITE, (int(self.x + 9), int(self.y - 7)), 5)
            pygame.draw.circle(surface, INK, (int(self.x - 8), int(self.y - 7)), 2)
            pygame.draw.circle(surface, INK, (int(self.x + 8), int(self.y - 7)), 2)
            pygame.draw.arc(surface, INK,
                            pygame.Rect(int(self.x - 8), int(self.y - 1), 16, 10), 0.2, 2.9, 2)
        elif self.is_titanic:
            titan_size = int((38 + min(self.type - 50, 20)) * self.visual_scale)
            pygame.draw.circle(surface, (55, 75, 95),
                               (int(self.x), int(self.y)), titan_size)
            pygame.draw.rect(surface, (30, 45, 65),
                             (int(self.x - titan_size), int(self.y - 8),
                              titan_size * 2, titan_size // 2), border_radius=12)
            for offset in (-24, 0, 24):
                pygame.draw.circle(surface, (75, 95, 115),
                                   (int(self.x + offset), int(self.y - 12)), 10)
            pygame.draw.circle(surface, (255, 215, 90),
                               (int(self.x - 14), int(self.y - 8)), 5)
            pygame.draw.circle(surface, (255, 215, 90),
                               (int(self.x + 14), int(self.y - 8)), 5)
        elif self.is_sea_monster:
            monster_size = int((30 + min(self.type - 26, 20)) * self.visual_scale)
            pygame.draw.circle(surface, (45, 120, 110),
                               (int(self.x), int(self.y)), monster_size)
            for angle in (0.2, 1.5, 2.8, 4.1, 5.4):
                eye_x = int(self.x + math.cos(angle) * monster_size * 0.65)
                eye_y = int(self.y + math.sin(angle) * monster_size * 0.65)
                pygame.draw.circle(surface, (170, 230, 210), (eye_x, eye_y), 7)
                pygame.draw.circle(surface, INK, (eye_x, eye_y), 3)
            pygame.draw.polygon(surface, (30, 85, 75), [
                (int(self.x - monster_size), int(self.y + 5)),
                (int(self.x - monster_size - 18), int(self.y + 28)),
                (int(self.x - monster_size // 2), int(self.y + 16)),
            ])
        else:
            # Tail, body, and dorsal fin create a cartoony shark silhouette.
            pygame.draw.circle(surface, (80, 95, 135), (int(self.x - 14), int(self.y)), size // 2)
            pygame.draw.polygon(surface, (80, 95, 135), [
                (int(self.x - 14), int(self.y - 4)),
                (int(self.x - 34), int(self.y - 16 + tail_wag)),
                (int(self.x - 31), int(self.y + 9 - tail_wag)),
            ])
            pygame.draw.polygon(surface, (80, 95, 135), [
                (int(self.x - 5), int(self.y - size // 2)),
                (int(self.x - 18), int(self.y - size)),
                (int(self.x + 1), int(self.y - size // 2 + 2)),
            ])
            pygame.draw.circle(surface, (100, 115, 155), (int(self.x), int(self.y)), size)
            pygame.draw.polygon(surface, (100, 115, 155), [
                (int(self.x + size - 3), int(self.y)),
                (int(self.x + size + 9), int(self.y - 10)),
                (int(self.x + size + 9), int(self.y + 10)),
            ])
            pygame.draw.circle(surface, WHITE, (int(self.x + 9), int(self.y - 7)), 4)
            pygame.draw.circle(surface, INK, (int(self.x + 10), int(self.y - 7)), 2)
            pygame.draw.arc(surface, INK,
                            pygame.Rect(int(self.x + 5), int(self.y - 2), 15, 9), 3.7, 6.0, 2)

        if self.is_speedy:
            pygame.draw.circle(surface, (105, 235, 250),
                               (int(self.x), int(self.y)), size + 7, 3)
        elif self.is_armored:
            pygame.draw.circle(surface, (205, 215, 225),
                               (int(self.x), int(self.y)), size + 7, 4)
        elif self.is_splitter:
            pygame.draw.circle(surface, (135, 245, 135),
                               (int(self.x), int(self.y)), size + 7, 3)

        # Health bar.
        if self.slow_timer > 0:
            pygame.draw.circle(surface, (160, 240, 255),
                               (int(self.x), int(self.y)), size + 5, 2)
        bar_width = 112 if self.is_boss else (36 if self.is_split_child else 48)
        bar_x = int(self.x - bar_width // 2)
        bar_y = int(self.y - size - 16)
        bar_height = 10
        pygame.draw.rect(
            surface, INK,
            (bar_x - 2, bar_y - 2, bar_width + 4, bar_height),
            border_radius=4,
        )
        health_ratio = max(0, self.health / self.max_health)
        health_color = RED if self.is_boss else (GREEN if health_ratio > 0.5 else RED)
        pygame.draw.rect(
            surface, health_color,
            (bar_x, bar_y, int(bar_width * health_ratio), bar_height - 4),
            border_radius=3,
        )

        # Draw the remaining health number above the health bar.
        health_font = pygame.font.SysFont("arialrounded", 14, bold=True)
        name_text = health_font.render(self.enemy_name(), True, WHITE)
        surface.blit(name_text,
                     (int(self.x - name_text.get_width() // 2), bar_y - 34))
        health_text = health_font.render(str(max(0, int(self.health))), True, WHITE)
        surface.blit(health_text,
                     (int(self.x - health_text.get_width() // 2), bar_y - 18))

    def enemy_name(self):
        """Return a readable enemy name for each type tier."""
        if self.is_split_child:
            return f"Splitling {self.type}"
        if self.is_boss:
            if self.boss_surging:
                return f"{self.boss_name} - Tidal Surge!"
            return self.boss_name
        if self.is_titanic:
            name = f"Titanic {self.type}"
        elif self.is_sea_monster:
            name = f"Sea Monster {self.type}"
        elif self.is_ship:
            name = f"Ship {self.type}"
        elif self.is_octopus:
            name = f"Octopus {self.type}"
        else:
            name = f"Shark {self.type}"

        if self.is_speedy:
            return f"Swift {name}"
        if self.is_armored:
            return f"Armored {name}"
        if self.is_splitter:
            return f"Splitter {name}"
        return name


class Net:
    """A projectile fired from a tower toward a shark."""

    def __init__(self, x, y, target, damage):
        self.x = x
        self.y = y
        self.target = target
        self.damage = damage
        self.speed = 420
        self.dead = False
        self.impact_position = None
        self.impact_color = (135, 235, 255)

    def update(self, dt: float):
        """Move to the target and damage it on hit."""
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        if distance < 14:
            self.target.take_damage(self.damage)
            self.target.slow_timer = max(self.target.slow_timer, 0.9)
            self.impact_position = (self.target.x, self.target.y)
            self.dead = True
            return

        if distance:
            self.x += dx / distance * self.speed * dt
            self.y += dy / distance * self.speed * dt

    def draw(self, surface):
        pygame.draw.circle(surface, (205, 248, 255), (int(self.x), int(self.y)), 8)
        pygame.draw.circle(surface, (55, 117, 180), (int(self.x), int(self.y)), 8, 2)
        pygame.draw.line(surface, (55, 117, 180),
                         (int(self.x - 5), int(self.y)), (int(self.x + 5), int(self.y)), 2)
        pygame.draw.line(surface, (55, 117, 180),
                         (int(self.x), int(self.y - 5)), (int(self.x), int(self.y + 5)), 2)


class BearTrap:
    """A slower, more damaging trap projectile fired by bear-trap towers."""

    def __init__(self, x, y, target, damage, sharks):
        self.x = x
        self.y = y
        self.target = target
        self.damage = damage
        self.sharks = sharks
        self.speed = 300
        self.dead = False
        self.impact_position = None
        self.impact_color = (220, 205, 170)

    def update(self, dt: float):
        """Move toward the target, then deal heavy damage on impact."""
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        if distance < 16:
            self.target.take_damage(self.damage)
            for shark in self.sharks:
                if shark is not self.target and math.hypot(
                        shark.x - self.target.x, shark.y - self.target.y) <= 48:
                    shark.take_damage(self.damage * 0.35)
            self.impact_position = (self.target.x, self.target.y)
            self.dead = True
            return

        if distance:
            self.x += dx / distance * self.speed * dt
            self.y += dy / distance * self.speed * dt

    def draw(self, surface):
        x, y = int(self.x), int(self.y)
        pygame.draw.circle(surface, (185, 190, 195), (x, y), 11)
        pygame.draw.line(surface, (75, 78, 82), (x - 9, y - 9), (x + 9, y + 9), 4)
        pygame.draw.line(surface, (75, 78, 82), (x + 9, y - 9), (x - 9, y + 9), 4)


class Tower:
    """A net launcher that targets the shark nearest to the end of the route."""

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.level = 1
        self.range = 115
        self.damage = 12
        self.cooldown = 0.75
        self.timer = 0
        self.recoil = 0.0
        self.net_tower = True  # Distinguish between net, trap, and lighthouse towers
        self.lighthouse = False
        self.trident = False
        self.cost = 50
        self.upgrade_cost = 75
        self.spent = 0
        self.upgrade_path = "Power"

    def upgrade(self):
        self.level += 1
        if self.upgrade_path == "Power":
            self.damage += max(8, int(self.damage * 0.35))
            self.range += 8
        else:
            self.cooldown = max(0.22, self.cooldown * 0.82)
            self.range += 5
        self.spent += self.upgrade_cost
        self.upgrade_cost = 75 + (self.level - 1) * 50

    def toggle_upgrade_path(self):
        self.upgrade_path = "Rapid" if self.upgrade_path == "Power" else "Power"

    def update(self, dt: float, sharks, nets):
        """Fire at the shark nearest the route exit while it is in range."""
        self.recoil = max(0.0, self.recoil - dt)
        self.timer -= dt
        if self.timer > 0:
            return

        candidates = [s for s in sharks
                      if math.hypot(s.x - self.x, s.y - self.y) <= self.range]
        if not candidates:
            return

        target = max(candidates, key=lambda s: s.route_index)
        if self.trident:
            nets.append(Trident(self.x, self.y - 18, target, self.damage, sharks))
        elif self.lighthouse:
            nets.append(LighthouseBeam(self.x, self.y - 24, target, self.damage))
        elif self.net_tower:
            nets.append(Net(self.x, self.y - 10, target, self.damage))
        else:
            nets.append(BearTrap(self.x, self.y - 10, target, self.damage, sharks))
        self.timer = self.cooldown
        self.recoil = 0.18

    def draw(self, surface, selected=False):
        if selected:
            pygame.draw.circle(surface, GOLD, (int(self.x), int(self.y)), 44, 3)
            pygame.draw.circle(surface, (255, 255, 255),
                               (int(self.x), int(self.y)), int(self.range), 2)
        # Wooden base and blue net cannon.
        recoil_pixels = int(6 * min(1.0, self.recoil / 0.18))
        barrel_y = int(self.y - 30 + recoil_pixels)
        muzzle_y = int(self.y - 20 + recoil_pixels)
        pygame.draw.circle(surface, (125, 82, 50), (int(self.x), int(self.y)), 23)
        pygame.draw.circle(surface, (91, 58, 38), (int(self.x), int(self.y)), 23, 4)
        pygame.draw.rect(surface, (210, 154, 91),
                         (int(self.x - 16), barrel_y, 32, 22), border_radius=7)
        if self.net_tower:
            pygame.draw.circle(surface, (70, 180, 202), (int(self.x), muzzle_y), 12)
            pygame.draw.circle(surface, WHITE, (int(self.x - 4), muzzle_y - 4), 3)
        else:
            pygame.draw.circle(surface, (175, 180, 185), (int(self.x), muzzle_y), 12)
            pygame.draw.line(surface, (70, 72, 76),
                             (int(self.x - 8), muzzle_y - 8),
                             (int(self.x + 8), muzzle_y + 8), 4)
            pygame.draw.line(surface, (70, 72, 76),
                             (int(self.x + 8), muzzle_y - 8),
                             (int(self.x - 8), muzzle_y + 8), 4)

        if self.trident:
            pygame.draw.circle(surface, (35, 95, 155), (int(self.x), muzzle_y), 14)
            pygame.draw.line(surface, GOLD,
                             (int(self.x), muzzle_y - 13),
                             (int(self.x), muzzle_y + 13), 4)
            pygame.draw.line(surface, GOLD,
                             (int(self.x), muzzle_y - 13),
                             (int(self.x - 9), muzzle_y - 3), 3)
            pygame.draw.line(surface, GOLD,
                             (int(self.x), muzzle_y - 13),
                             (int(self.x + 9), muzzle_y - 3), 3)

        # Draw lighthouse tower differently.
        if self.lighthouse:
            pygame.draw.polygon(surface, (238, 238, 210), [
                (int(self.x - 15), int(self.y + 18 + recoil_pixels)),
                (int(self.x - 9), int(self.y - 38 + recoil_pixels)),
                (int(self.x + 9), int(self.y - 38 + recoil_pixels)),
                (int(self.x + 15), int(self.y + 18 + recoil_pixels)),
            ])
            pygame.draw.rect(surface, RED,
                             (int(self.x - 12), int(self.y - 18 + recoil_pixels), 24, 10))
            pygame.draw.circle(surface, (255, 248, 170),
                               (int(self.x), int(self.y - 43 + recoil_pixels)), 14)
            pygame.draw.circle(surface, (255, 205, 82),
                               (int(self.x), int(self.y - 43 + recoil_pixels)), 8)

        if self.recoil > 0.13:
            pygame.draw.circle(surface, GOLD,
                               (int(self.x), int(self.y - 36 + recoil_pixels)), 4)

        # Small level badge.
        label = str(self.level)
        font = pygame.font.SysFont("arialrounded", 16, bold=True)
        badge = font.render(label, True, INK)
        surface.blit(badge, (int(self.x - badge.get_width() // 2), int(self.y - 8)))


class Button:
    """A reusable rectangular button."""

    def __init__(self, rect, text, action, enabled=True):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.action = action
        self.enabled = enabled

    def draw(self, surface, font):
        color = BUTTON if self.enabled else (100, 120, 130)
        pygame.draw.rect(surface, color, self.rect, border_radius=12)
        pygame.draw.rect(surface, INK, self.rect, 3, border_radius=12)
        text_surface = font.render(self.text, True, WHITE)
        surface.blit(text_surface,
                     (self.rect.centerx - text_surface.get_width() // 2,
                      self.rect.centery - text_surface.get_height() // 2))

    def contains(self, pos):
        return self.enabled and self.rect.collidepoint(pos)


class SharkTD:
    """The complete game state, event loop, and rendering code."""

    def __init__(self):
        pygame.init()
        pygame.mixer.init(frequency=22050, size=-16, channels=1)
        self.start_music()
        pygame.display.set_caption("Shark TD")
        self.display = pygame.display.set_mode((WIDTH, HEIGHT))
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arialrounded", 24, bold=True)
        self.big_font = pygame.font.SysFont("arialrounded", 52, bold=True)
        self.small_font = pygame.font.SysFont("arialrounded", 18, bold=True)

        # The route starts off-screen at the top and finishes off-screen at the bottom.
        self.map_names = [
            "Harbor", "River Bend", "Coral Loop", "Storm Strait",
            "Island Maze", "Deep Canyon", "Pirate Cove", "Lagoon Spiral",
        ]
        self.routes = [
            [(500, -30), (500, 115), (760, 115), (760, 255),
             (330, 255), (330, 410), (690, 410), (690, 560),
             (500, 560), (500, HEIGHT + 25)],
            [(180, -30), (180, 150), (820, 150), (820, 300),
             (420, 300), (420, 460), (740, 460), (740, 590),
             (500, 590), (500, HEIGHT + 25)],
            [(650, -30), (650, 130), (250, 130), (250, 290),
             (780, 290), (780, 440), (360, 440), (360, 590),
             (500, 590), (500, HEIGHT + 25)],
            [(500, -30), (500, 100), (220, 100), (220, 220),
             (780, 220), (780, 350), (220, 350), (220, 480),
             (600, 480), (600, HEIGHT + 25)],
            [(500, -30), (500, 120), (820, 120), (820, 220),
             (300, 220), (300, 340), (700, 340), (700, 470),
             (260, 470), (260, 590), (500, 590), (500, HEIGHT + 25)],
            [(180, -30), (180, 110), (350, 110), (350, 260),
             (760, 260), (760, 390), (520, 390), (520, 520),
             (820, 520), (820, 590), (500, 590), (500, HEIGHT + 25)],
            [(720, -30), (720, 170), (280, 170), (280, 330),
             (680, 330), (680, 430), (180, 430), (180, 590),
             (500, 590), (500, HEIGHT + 25)],
            [(380, -30), (380, 100), (650, 100), (650, 230),
             (240, 230), (240, 380), (820, 380), (820, 500),
             (460, 500), (460, 590), (500, 590), (500, HEIGHT + 25)],
        ]
        self.map_index = 0
        self.route = self.routes[self.map_index]

        self.save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")
        self.high_score = self.load_save()
        self.paused = False
        self.muted = False
        self.effects = []
        self.sound_effects = {}
        self.create_sound_effects()

        self.map_index = 0
        self.difficulty = "Normal"
        self.difficulty_presets = {
            "Easy": {"health": 12, "money": 75, "enemy_health": 0.80, "enemy_speed": 0.85, "reward": 1.15},
            "Normal": {"health": 10, "money": 50, "enemy_health": 1.00, "enemy_speed": 1.00, "reward": 1.00},
            "Hard": {"health": 8, "money": 100, "enemy_health": 1.25, "enemy_speed": 1.15, "reward": 0.85},
        }

        self.game_speed = 1
        self.animation_time = 0.0
        self.reset_game()
        self.state = "title"

        self.tutorial_step = 0
        self.show_tutorial = True
        self.settings_open = False
        self.fullscreen = False
        self.music_volume = 1.0
        self.effect_volume = 0.45
        self.leaderboard = []
        self.map_unlock_rounds = [0, 0, 0, 0, 10, 20, 30, 40]

    def load_save(self):
        """Load high round, achievements, and daily progress safely."""
        try:
            with open(self.save_path, "r", encoding="utf-8") as save_file:
                data = json.load(save_file)
                self.achievements = set(data.get("achievements", []))
                self.daily_catches = int(data.get("daily_catches", 0))
                self.daily_date = data.get("daily_date", "")
                self.catch_total = int(data.get("catch_total", 0))
                return int(data.get("high_round", 0))
        except (OSError, ValueError, json.JSONDecodeError):
            self.achievements = set()
            self.daily_catches = 0
            self.daily_date = ""
            self.catch_total = 0
            return 0

    def save_high_score(self):
        """Save the furthest round reached by the player."""
        self.high_score = max(self.high_score, self.round_number)
        try:
            with open(self.save_path, "w", encoding="utf-8") as save_file:
                json.dump({
                    "high_round": self.high_score,
                    "achievements": sorted(self.achievements),
                    "daily_catches": self.daily_catches,
                    "daily_date": self.daily_date,
                    "catch_total": self.catch_total,
                }, save_file)
        except OSError as error:
            print(f"Could not save game progress: {error}", file=sys.stderr)

    def reset_game(self):
        """Reset all run-specific values for a new game."""
        preset = self.difficulty_presets[self.difficulty]
        self.money = preset["money"]
        self.health = preset["health"]
        self.round_number = 0
        self.round_active = False
        self.towers = []
        self.sharks = []
        self.nets = []
        self.effects = []
        self.spawn_queue = []
        self.spawn_timer = 0
        self.boss_warning_timer = 0.0
        self.boss_warning_text = ""
        self.selected_tower = None
        self.buying_tower = False
        self.buying_tower_type = None
        self.next_wave_composition = self.build_wave(1)
        self.tutorial_step = 0
        self.show_tutorial = True

        self.play_button = Button(
            (WIDTH // 2 - 270, 400, 250, 64), "Click to Play", "play")
        self.dock_button = Button(
            (WIDTH // 2 + 20, 400, 250, 64), "Visit the Dock", "dock")
        self.dock_back_button = Button(
            (30, 28, 180, 52), "Back to Menu", "back")
        self.start_button = Button((20, 82, 190, 54), "Start Round", "start")
        self.upgrade_button = Button((220, 82, 190, 54), "Upgrade: 75", "upgrade")
        self.pause_button = Button((820, 82, 150, 54), "Pause", "pause")
        self.mute_button = Button((820, 20, 150, 54), "Mute", "mute")
        self.sell_button = Button((420, 82, 150, 54), "Sell", "sell")
        self.path_button = Button((590, 82, 210, 54), "Path: Power", "path")
        self.speed_button = Button(
            (SHOP_X + 20, 554, 240, 48), "Speed: 1x", "speed")
        self.speed_button.text = f"Speed: {self.game_speed}x"

    def start_music(self):
        """Create a simple original looping melody and play it in the background."""
        music_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shark_td_music.wav")

        if not os.path.exists(music_path):
            sample_rate = 22050
            notes = [220.00, 246.94, 293.66, 329.63,
                     293.66, 246.94, 220.00, 196.00,
                     246.94, 329.63, 369.99, 329.63,
                     293.66, 261.63, 246.94, 220.00,
                     329.63, 392.00, 440.00, 392.00,
                     369.99, 329.63, 293.66, 246.94]
            samples_per_note = sample_rate // 4

            with wave.open(music_path, "wb") as music_file:
                music_file.setnchannels(1)
                music_file.setsampwidth(2)
                music_file.setframerate(sample_rate)

                for frequency in notes:
                    for index in range(samples_per_note):
                        progress = index / samples_per_note
                        envelope = min(1.0, progress * 8) * min(1.0, (1.0 - progress) * 8)
                        tone = math.sin(2 * math.pi * frequency * index / sample_rate)
                        harmony = 0.45 * math.sin(2 * math.pi * frequency * 2 * index / sample_rate)
                        bass = 0.30 * math.sin(2 * math.pi * (frequency / 2) * index / sample_rate)
                        sample = int(10500 * envelope * (tone + harmony + bass))
                        music_file.writeframesraw(struct.pack("<h", max(-32767, min(32767, sample))))

        pygame.mixer.music.load(music_path)
        pygame.mixer.music.set_volume(1.0)
        pygame.mixer.music.play(-1)

    def create_sound_effects(self):
        """Create short original WAV effects for purchases and game events."""
        effect_definitions = {
            "purchase": (523.25, 0.12), "upgrade": (659.25, 0.16),
            "sell": (196.00, 0.15), "round": (329.63, 0.20),
            "catch": (880.00, 0.10), "escape": (130.81, 0.22),
            "gameover": (98.00, 0.55), "win": (987.77, 0.60),
            "boss": (740.00, 0.42),
        }
        sample_rate = 22050

        for name, (frequency, duration) in effect_definitions.items():
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"effect_{name}.wav")
            if not os.path.exists(path):
                sample_count = int(sample_rate * duration)
                with wave.open(path, "wb") as sound_file:
                    sound_file.setnchannels(1)
                    sound_file.setsampwidth(2)
                    sound_file.setframerate(sample_rate)
                    for index in range(sample_count):
                        progress = index / sample_count
                        envelope = (1 - progress) ** 2
                        tone = math.sin(2 * math.pi * frequency * index / sample_rate)
                        sample = int(6500 * envelope * tone)
                        sound_file.writeframesraw(struct.pack("<h", max(-32767, min(32767, sample))))

            try:
                self.sound_effects[name] = pygame.mixer.Sound(path)
                self.sound_effects[name].set_volume(0.45)
            except pygame.error:
                pass

    def play_effect(self, name):
        """Play a sound effect unless the game is muted."""
        if not self.muted and name in self.sound_effects:
            self.sound_effects[name].play()

    def start_round(self):
        """Start the wave whose contents were previewed in the HUD."""
        if self.round_active:
            return
        self.round_number += 1
        self.spawn_queue = [
            (enemy_type, False)
            for enemy_type, count in self.next_wave_composition
            for _ in range(count)
        ]
        random.shuffle(self.spawn_queue)
        if self.round_number % 10 == 0:
            self.boss_warning_text = self.boss_name_for_round(self.round_number)
            boss_type = max(enemy_type for enemy_type, _ in self.next_wave_composition)
            self.spawn_queue.insert(0, (boss_type, True))
            self.boss_warning_timer = 4.5
        self.spawn_timer = 0
        self.round_active = True
        self.advance_tutorial(2)
        self.play_effect("round")

    @staticmethod
    def boss_name_for_round(round_number):
        return BOSS_NAMES[(round_number // 10 - 1) % len(BOSS_NAMES)]

    def build_wave(self, round_number):
        """Return a deterministic composition so players can plan around each wave."""
        opening_waves = {
            1: [(1, 5)],
            2: [(1, 6), (2, 2)],
            3: [(1, 7), (2, 3)],
            4: [(2, 6), (3, 2)],
            5: [(1, 5), (3, 4), (5, 1)],
            6: [(2, 5), (4, 3), (6, 2)],
            7: [(2, 6), (4, 3), (7, 1)],
            8: [(3, 6), (5, 3), (8, 1)],
            9: [(4, 6), (6, 3), (9, 1)],
            10: [(4, 7), (7, 3), (10, 1)],
        }
        if round_number in opening_waves:
            return opening_waves[round_number]

        available = self.available_enemy_types(round_number)
        featured = available[-1]
        count = min(5 + round_number * 2, 45)
        featured_count = max(1, count // 4)
        supporting = available[max(0, len(available) - 3):-1]
        composition = [(featured, featured_count)]
        if supporting:
            support_count = count - featured_count
            quotient, remainder = divmod(support_count, len(supporting))
            composition.extend(
                (enemy_type, quotient + (index < remainder))
                for index, enemy_type in enumerate(supporting)
                if quotient + (index < remainder) > 0
            )
        else:
            composition[0] = (featured, count)
        return composition

    def wave_summary(self):
        """Describe the exact upcoming wave in a compact HUD string."""
        labels = []
        for enemy_type, count in self.next_wave_composition:
            if enemy_type >= 50:
                kind = f"Titanic {enemy_type}"
            elif enemy_type >= 26:
                kind = f"Monster {enemy_type}"
            elif enemy_type >= 11:
                kind = f"Ship {enemy_type}"
            elif enemy_type >= 6:
                kind = f"Octopus {enemy_type}"
            else:
                kind = f"Shark {enemy_type}"
            if enemy_type in SPEEDY_ENEMY_TYPES:
                kind = f"Swift {kind}"
            elif enemy_type in ARMORED_ENEMY_TYPES:
                kind = f"Armored {kind}"
            elif enemy_type in SPLITTER_ENEMY_TYPES:
                kind = f"Splitter {kind}"
            labels.append(f"{count}x {kind}")
        return ", ".join(labels[:3])

    def spawn_shark(self):
        if self.spawn_queue:
            shark_type, is_boss = self.spawn_queue.pop(0)
            boss_name = self.boss_name_for_round(self.round_number) if is_boss else ""
            shark = Shark(shark_type, self.route, is_boss, boss_name)
            preset = self.difficulty_presets[self.difficulty]
            shark.max_health = int(shark.max_health * preset["enemy_health"])
            shark.health = shark.max_health
            shark.speed = min(shark.speed * preset["enemy_speed"], 190)
            shark.reward = int(shark.reward * preset["reward"])
            self.sharks.append(shark)

    def point_on_path(self, pos):
        """Return True when pos is close to the shark route."""
        for index in range(len(self.route) - 1):
            ax, ay = self.route[index]
            bx, by = self.route[index + 1]
            dx, dy = bx - ax, by - ay
            length_squared = dx * dx + dy * dy
            if length_squared == 0:
                continue
            t = max(0, min(1, ((pos[0] - ax) * dx + (pos[1] - ay) * dy) / length_squared))
            px = ax + t * dx
            py = ay + t * dy
            if math.hypot(pos[0] - px, pos[1] - py) < 48:
                return True
        return False

    def handle_play_click(self, pos):
        """Handle tower shop, placement, selection, and upgrades during play."""
        if self.upgrade_button.contains(pos) and self.selected_tower:
            upgrade_cost = self.selected_tower.upgrade_cost
            if self.money >= upgrade_cost:
                self.money -= upgrade_cost
                self.selected_tower.upgrade()
                self.add_effect("Upgrade!", self.selected_tower.x, self.selected_tower.y - 36, GOLD)
                self.advance_tutorial(4)
                self.play_effect("upgrade")
            return
        if self.path_button.contains(pos) and self.selected_tower:
            self.selected_tower.toggle_upgrade_path()
            self.path_button.text = f"Path: {self.selected_tower.upgrade_path}"
            return
        if self.sell_button.contains(pos) and self.selected_tower:
            refund = int((self.selected_tower.cost + self.selected_tower.spent) * 0.60)
            self.money += refund
            self.towers.remove(self.selected_tower)
            self.selected_tower = None
            self.play_effect("sell")
            return
        if self.start_button.contains(pos):
            self.start_round()
            return
        if self.pause_button.contains(pos):
            self.paused = not self.paused
            self.pause_button.text = "Resume" if self.paused else "Pause"
            return
        if self.mute_button.contains(pos):
            self.toggle_mute()
            self.mute_button.text = "Unmute" if self.muted else "Mute"
            return
        if self.speed_button.contains(pos):
            self.cycle_game_speed()
            return

        if pos[0] >= SHOP_X:
            net_card = pygame.Rect(SHOP_X + 20, 110, 260, 82)
            trap_card = pygame.Rect(SHOP_X + 20, 198, 260, 82)
            lighthouse_card = pygame.Rect(SHOP_X + 20, 286, 260, 82)
            trident_card = pygame.Rect(SHOP_X + 20, 374, 260, 82)
            if net_card.collidepoint(pos) and self.money >= 50:
                self.buying_tower = True
                self.buying_tower_type = "net"
                self.selected_tower = None
                self.advance_tutorial(1)
            if trap_card.collidepoint(pos) and self.money >= 100:
                self.buying_tower = True
                self.buying_tower_type = "trap"
                self.selected_tower = None
                self.advance_tutorial(1)
            if lighthouse_card.collidepoint(pos) and self.money >= 500:
                self.buying_tower = True
                self.buying_tower_type = "lighthouse"
                self.selected_tower = None
                self.advance_tutorial(1)
            if trident_card.collidepoint(pos) and self.money >= 2500:
                self.buying_tower = True
                self.buying_tower_type = "trident"
                self.selected_tower = None
                self.advance_tutorial(1)
            return

        # Select an existing tower when it is clicked.
        for tower in self.towers:
            if math.hypot(pos[0] - tower.x, pos[1] - tower.y) < 30:
                self.selected_tower = tower
                self.buying_tower = False
                self.advance_tutorial(3)
                self.path_button.text = f"Path: {tower.upgrade_path}"
                return

        # Otherwise place a purchased tower on an open part of the map.
        if self.buying_tower:
            if self.position_is_available(pos):
                tower = Tower(pos[0], pos[1])
                if self.buying_tower_type == "trap":
                    tower.net_tower = False
                    tower.range = 82
                    tower.damage = 22
                    tower.cooldown = 1.10
                    tower.cost = 100
                    self.money -= 100
                elif self.buying_tower_type == "lighthouse":
                    tower.lighthouse = True
                    tower.range = 180
                    tower.damage = 65
                    tower.cooldown = 0.90
                    tower.cost = 500
                    self.money -= 500
                elif self.buying_tower_type == "trident":
                    tower.trident = True
                    tower.net_tower = False
                    tower.range = 220
                    tower.damage = 220
                    tower.cooldown = 0.55
                    tower.cost = 2500
                    self.money -= 2500
                else:
                    self.money -= 50
                self.towers.append(tower)
                self.selected_tower = tower
                self.buying_tower = False
                self.buying_tower_type = None
                self.advance_tutorial(2)
                self.add_effect("Tower placed", tower.x, tower.y - 35, WHITE)
                self.play_effect("purchase")
            return

        self.selected_tower = None

    def toggle_fullscreen(self):
        """Toggle between fullscreen and windowed display modes."""
        self.fullscreen = not getattr(self, "fullscreen", False)
        if self.fullscreen:
            self.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.display = pygame.display.set_mode((WIDTH, HEIGHT))

    def screen_to_game(self, pos):
        """Convert window coordinates to the fixed logical game canvas."""
        window_width, window_height = self.display.get_size()
        scale = min(window_width / WIDTH, window_height / HEIGHT)
        offset_x = (window_width - WIDTH * scale) / 2
        offset_y = (window_height - HEIGHT * scale) / 2
        return (
            int((pos[0] - offset_x) / scale),
            int((pos[1] - offset_y) / scale),
        )

    def mouse_game_position(self):
        return self.screen_to_game(pygame.mouse.get_pos())

    def advance_tutorial(self, step):
        if self.show_tutorial:
            self.tutorial_step = max(self.tutorial_step, step)
            if self.tutorial_step >= 4:
                self.show_tutorial = False

    def add_effect(self, text, x, y, color):
        self.effects.append({
            "kind": "text",
            "text": text, "x": float(x), "y": float(y), "color": color,
            "life": 1.0, "max_life": 1.0,
        })

    def add_splash_effect(self, x, y, color, max_radius=30):
        self.effects.append({
            "kind": "splash",
            "x": float(x), "y": float(y), "color": color,
            "radius": 4.0, "max_radius": float(max_radius),
            "life": 0.32, "max_life": 0.32,
        })

    def add_bubble_burst(self, x, y, color, count):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(24, 72)
            life = random.uniform(0.35, 0.7)
            self.effects.append({
                "kind": "bubble",
                "x": float(x), "y": float(y), "color": color,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 28,
                "radius": random.randint(2, 5),
                "life": life, "max_life": life,
            })

    def set_game_speed(self, speed):
        self.game_speed = speed
        self.speed_button.text = f"Speed: {speed}x"

    def cycle_game_speed(self):
        speeds = (1, 2, 3)
        next_index = (speeds.index(self.game_speed) + 1) % len(speeds)
        self.set_game_speed(speeds[next_index])

    def toggle_mute(self):
        """Mute or restore the background music."""
        self.muted = not self.muted
        pygame.mixer.music.set_volume(0.0 if self.muted else 1.0)

    def update(self, dt: float):
        """Update spawn, enemy, projectile, and tower logic."""
        if self.paused:
            return

        if self.state != "playing":
            return
        dt *= self.game_speed
        self.animation_time += dt
        self.boss_warning_timer = max(0.0, self.boss_warning_timer - dt)

        if self.round_active and self.spawn_queue:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                self.spawn_shark()
                self.spawn_timer = 0.75

        for tower in self.towers:
            tower.update(dt, self.sharks, self.nets)

        for net in self.nets:
            net.update(dt)
            if net.impact_position is not None:
                self.add_splash_effect(
                    *net.impact_position, net.impact_color)
                net.impact_position = None

        self.nets = [net for net in self.nets if not net.dead]

        sharks_to_keep = []
        split_children = []
        for shark in self.sharks:
            escaped = shark.update(dt)
            if escaped:
                self.health -= 1
                self.add_effect("Health -1", shark.x, shark.y, RED)
                self.play_effect("escape")
                if self.health <= 0:
                    self.health = 0
                    self.state = "gameover"
                    self.play_effect("gameover")
            elif shark.health <= 0:
                self.money += shark.reward
                self.register_catch()
                split_children.extend(shark.split_children())
                if shark.is_boss:
                    self.add_effect(
                        f"{shark.boss_name} defeated!", shark.x, shark.y - 42, GOLD)
                    self.add_splash_effect(
                        shark.x, shark.y, GOLD, max_radius=72)
                    self.add_bubble_burst(
                        shark.x, shark.y, (255, 230, 145), 24)
                    self.play_effect("boss")
                else:
                    self.add_effect(f"+${shark.reward}", shark.x, shark.y, GOLD)
                    self.add_splash_effect(
                        shark.x, shark.y, (170, 240, 255), max_radius=34)
                    self.add_bubble_burst(
                        shark.x, shark.y, (195, 245, 255), 8)
                    self.play_effect("catch")
            else:
                sharks_to_keep.append(shark)
        self.sharks = sharks_to_keep + split_children

        if self.round_active and not self.spawn_queue and not self.sharks:
            self.round_active = False
            self.next_wave_composition = self.build_wave(self.round_number + 1)
            self.save_high_score()
            if self.round_number >= 100:
                self.state = "win"
                self.play_effect("win")

        for effect in self.effects:
            effect["life"] -= dt
            if effect["kind"] == "text":
                effect["y"] -= 24 * dt
            elif effect["kind"] == "splash":
                progress = 1 - effect["life"] / effect["max_life"]
                effect["radius"] = 4 + (
                    effect["max_radius"] - 4) * progress
            else:
                effect["x"] += effect["vx"] * dt
                effect["y"] += effect["vy"] * dt
                effect["vy"] -= 34 * dt
        self.effects = [effect for effect in self.effects if effect["life"] > 0]

    def draw_route(self):
        """Draw the ocean and the meandering shark path."""
        self.screen.fill(OCEAN)
        pygame.draw.rect(self.screen, SKY, (0, 0, PLAY_WIDTH, TOP_HEIGHT))

        for row in range(8):
            base_y = TOP_HEIGHT + 35 + row * 78
            points = [
                (x, int(base_y + math.sin(
                    x * 0.018 + self.animation_time * 1.4 + row) * 4))
                for x in range(0, PLAY_WIDTH + 1, 28)
            ]
            pygame.draw.lines(self.screen, (50, 165, 201), False, points, 1)

        # A thick path with a small white border makes the route easy to read.
        pygame.draw.lines(self.screen, WHITE, False,
                          [(x, y) for x, y in self.route], 82)
        pygame.draw.lines(self.screen, PATH, False,
                          [(x, y) for x, y in self.route], 68)

        # Bubbles rise and wrap back to the bottom of the playfield.
        water_height = HEIGHT - TOP_HEIGHT
        for index in range(12):
            phase = index * 71 + self.animation_time * (24 + index % 3 * 5)
            x = int((index * 83 + math.sin(phase * 0.025) * 18) % PLAY_WIDTH)
            y = HEIGHT - int(phase % water_height)
            radius = 2 + index % 3
            pygame.draw.circle(self.screen, WATER_DARK, (x, y), radius, 1)
            pygame.draw.circle(
                self.screen, (125, 220, 240),
                (x - 1, y - 1), max(1, radius // 2), 1)

    def draw_hud(self):
        """Draw money, health, and round information across the top."""
        pygame.draw.rect(self.screen, (28, 82, 105), (0, 0, PLAY_WIDTH, TOP_HEIGHT))
        money_text = self.font.render(f"Money: ${self.money}", True, GOLD)
        health_text = self.font.render(f"Health: {self.health}", True, RED)
        round_text = self.font.render(f"Round: {self.round_number}", True, WHITE)
        self.screen.blit(money_text, (25, 22))
        self.screen.blit(health_text, (240, 22))
        self.screen.blit(round_text, (430, 22))

        next_round = self.round_number + 1
        preview = f"Next: {self.wave_summary()}"
        preview_text = self.small_font.render(preview, True, WHITE)
        self.screen.blit(preview_text, (550, 10))
        if next_round % 10 == 0:
            detail = f"BOSS: {self.boss_name_for_round(next_round)}"
            detail_color = GOLD
        else:
            detail = f"Map {self.map_index + 1}"
            detail_color = WHITE
        detail_text = self.small_font.render(detail, True, detail_color)
        self.screen.blit(detail_text, (550, 40))

    def draw_shop(self):
        """Draw the right-side shop and tower details."""
        pygame.draw.rect(self.screen, SHOP, (SHOP_X, 0, WIDTH - SHOP_X, HEIGHT))
        pygame.draw.line(self.screen, INK, (SHOP_X, 0), (SHOP_X, HEIGHT), 4)

        title = self.font.render("SHOP", True, WHITE)
        self.screen.blit(title, (SHOP_X + 20, 82))

        card = pygame.Rect(SHOP_X + 20, 110, 260, 82)
        card_color = (46, 93, 118) if self.money >= 50 else (70, 87, 96)
        pygame.draw.rect(self.screen, card_color, card, border_radius=14)
        pygame.draw.rect(self.screen, INK, card, 3, border_radius=14)

        trap_card = pygame.Rect(SHOP_X + 20, 198, 260, 82)
        trap_card_color = (92, 69, 96) if self.money >= 100 else (70, 87, 96)
        pygame.draw.rect(self.screen, trap_card_color, trap_card, border_radius=14)
        pygame.draw.rect(self.screen, INK, trap_card, 3, border_radius=14)

        lighthouse_card = pygame.Rect(SHOP_X + 20, 286, 260, 82)
        lighthouse_color = (255, 205, 82) if self.money >= 500 else (70, 87, 96)
        pygame.draw.rect(self.screen, lighthouse_color, lighthouse_card, border_radius=14)
        pygame.draw.rect(self.screen, INK, lighthouse_card, 3, border_radius=14)

        trident_card = pygame.Rect(SHOP_X + 20, 374, 260, 82)
        trident_color = (255, 215, 90) if self.money >= 2500 else (70, 87, 96)
        pygame.draw.rect(self.screen, trident_color, trident_card, border_radius=14)
        pygame.draw.rect(self.screen, INK, trident_card, 3, border_radius=14)

        # Preview net tower inside the first card.
        pygame.draw.circle(self.screen, (125, 82, 50),
                           (SHOP_X + 65, 151), 21)
        pygame.draw.circle(self.screen, (70, 180, 202),
                           (SHOP_X + 65, 143), 11)
        name = self.font.render("Net Tower", True, WHITE)
        cost = self.font.render("$50", True, GOLD)
        detail = self.small_font.render("Fast shots; slows targets", True, WHITE)
        self.screen.blit(name, (SHOP_X + 100, 125))
        self.screen.blit(cost, (SHOP_X + 100, 154))
        self.screen.blit(detail, (SHOP_X + 100, 172))

        # Preview bear-trap tower inside the second card.
        pygame.draw.circle(self.screen, (125, 82, 50),
                           (SHOP_X + 65, 239), 21)
        pygame.draw.circle(self.screen, (175, 180, 185),
                           (SHOP_X + 65, 231), 11)
        pygame.draw.line(self.screen, (70, 72, 76),
                         (SHOP_X + 57, 223), (SHOP_X + 73, 239), 3)
        pygame.draw.line(self.screen, (70, 72, 76),
                         (SHOP_X + 73, 223), (SHOP_X + 57, 239), 3)
        trap_name = self.font.render("Trap Tower", True, WHITE)
        trap_cost = self.font.render("$100", True, GOLD)
        trap_detail = self.small_font.render("Heavy splash damage", True, WHITE)
        self.screen.blit(trap_name, (SHOP_X + 100, 213))
        self.screen.blit(trap_cost, (SHOP_X + 100, 242))
        self.screen.blit(trap_detail, (SHOP_X + 100, 260))

        # Preview lighthouse tower inside the third card.
        pygame.draw.polygon(self.screen, (238, 238, 210), [
            (SHOP_X + 52, 348),
            (SHOP_X + 65, 306),
            (SHOP_X + 78, 348),
        ])
        pygame.draw.rect(self.screen, RED,
                         (SHOP_X + 58, 314, 14, 8))
        pygame.draw.circle(self.screen, (255, 248, 170),
                           (SHOP_X + 65, 302), 10)
        lighthouse_name = self.font.render("Lighthouse", True, INK)
        lighthouse_cost = self.font.render("$500", True, INK)
        lighthouse_detail = self.small_font.render("Long range; excels vs ships", True, INK)
        self.screen.blit(lighthouse_name, (SHOP_X + 100, 301))
        self.screen.blit(lighthouse_cost, (SHOP_X + 100, 330))
        self.screen.blit(lighthouse_detail, (SHOP_X + 100, 348))

        # Preview trident tower inside the fourth card.
        pygame.draw.circle(self.screen, (35, 95, 155),
                           (SHOP_X + 65, 415), 24)
        pygame.draw.circle(self.screen, (100, 190, 230),
                           (SHOP_X + 65, 415), 24, 3)
        pygame.draw.line(self.screen, GOLD,
                         (SHOP_X + 48, 415), (SHOP_X + 82, 415), 5)
        pygame.draw.line(self.screen, GOLD,
                         (SHOP_X + 65, 390), (SHOP_X + 65, 440), 5)
        pygame.draw.line(self.screen, GOLD,
                         (SHOP_X + 65, 390), (SHOP_X + 52, 402), 4)
        pygame.draw.line(self.screen, GOLD,
                         (SHOP_X + 65, 390), (SHOP_X + 78, 402), 4)
        trident_name = self.font.render("Trident Cannon", True, INK)
        trident_cost = self.font.render("$2500", True, INK)
        trident_detail = self.small_font.render("Heavy hit; splashes nearby", True, INK)
        self.screen.blit(trident_name, (SHOP_X + 100, 389))
        self.screen.blit(trident_cost, (SHOP_X + 100, 418))
        self.screen.blit(trident_detail, (SHOP_X + 100, 436))

        # Tower selection panel on the left side of the play area.
        pygame.draw.rect(self.screen, (23, 48, 74),
                         (20, 140, 390, 120), border_radius=14)
        pygame.draw.rect(self.screen, INK,
                         (20, 140, 390, 120), 3, border_radius=14)
        selected_title = self.font.render("Tower Stats", True, WHITE)
        self.screen.blit(selected_title, (38, 148))

        if self.selected_tower:
            stats = [
                f"Level: {self.selected_tower.level}",
                f"Damage: {self.selected_tower.damage}",
                f"Range: {int(self.selected_tower.range)}",
                f"Fire rate: {1 / self.selected_tower.cooldown:.1f}/sec",
            ]
            for index, stat in enumerate(stats):
                stat_surface = self.small_font.render(stat, True, WHITE)
                self.screen.blit(stat_surface, (38, 180 + index * 18))
            self.upgrade_button.text = f"Upgrade: {self.selected_tower.upgrade_cost}"
            self.upgrade_button.enabled = self.money >= self.selected_tower.upgrade_cost
            self.path_button.text = f"Path: {self.selected_tower.upgrade_path}"
            self.path_button.enabled = True
        else:
            empty = self.small_font.render("Click a tower to inspect", True, (190, 220, 230))
            self.screen.blit(empty, (38, 180))
            self.upgrade_button.enabled = False
            self.path_button.text = "Choose upgrade path"
            self.path_button.enabled = False
        self.upgrade_button.draw(self.screen, self.small_font)
        self.path_button.draw(self.screen, self.small_font)

        self.start_button.enabled = not self.round_active
        self.start_button.draw(self.screen, self.small_font)

        self.sell_button.enabled = self.selected_tower is not None
        self.sell_button.draw(self.screen, self.small_font)

        daily = self.small_font.render(
            f"Today's catches: {self.daily_catches if self.daily_date == date.today().isoformat() else 0}",
            True, (190, 220, 230))
        self.screen.blit(daily, (SHOP_X + 20, 490))
        achievements = self.small_font.render(
            f"Achievements: {len(self.achievements)}/3", True, (190, 220, 230))
        self.screen.blit(achievements, (SHOP_X + 20, 516))
        if self.state == "playing":
            self.speed_button.text = f"Speed: {self.game_speed}x"
            self.speed_button.draw(self.screen, self.small_font)

    def draw_title(self):
        """Draw the title screen."""
        self.screen.fill(SKY)
        pygame.draw.circle(self.screen, GOLD, (1100, 120), 58)
        pygame.draw.rect(self.screen, OCEAN, (0, 520, WIDTH, 200))

        title_shadow = self.big_font.render("Shark TD", True, (20, 72, 102))
        title = self.big_font.render("Shark TD", True, WHITE)
        title_rect = title.get_rect(center=(WIDTH // 2, 210))
        self.screen.blit(title_shadow, title_rect.move(5, 7))
        self.screen.blit(title, title_rect)

        subtitle = self.font.render("Defend the harbor with net towers!", True, INK)
        self.screen.blit(subtitle,
                         (WIDTH // 2 - subtitle.get_width() // 2, 290))

        self.play_button.draw(self.screen, self.font)
        self.dock_button.draw(self.screen, self.font)

        # Decorative shark on the title screen.
        pygame.draw.circle(self.screen, (100, 115, 155), (190, 590), 48)
        pygame.draw.polygon(self.screen, (80, 95, 135), [(145, 590), (85, 550), (95, 620)])
        pygame.draw.polygon(self.screen, (80, 95, 135), [(170, 550), (145, 500), (205, 545)])

        # Map selection cards beneath the play button.
        for map_index, name in enumerate(self.map_names):
            column = map_index % 4
            row = map_index // 4
            x = 290 + column * 175
            y = 520 + row * 74
            card = pygame.Rect(x, y, 150, 54)
            unlocked = self.map_is_unlocked(map_index)
            card_color = (
                GOLD if map_index == self.map_index else
                (55, 120, 145) if unlocked else (65, 75, 82)
            )
            pygame.draw.rect(self.screen, card_color, card, border_radius=10)
            pygame.draw.rect(self.screen, INK, card, 3, border_radius=10)
            label_text = (
                name if unlocked else
                f"{name} (R{self.map_unlock_rounds[map_index]})"
            )
            label = self.small_font.render(
                label_text, True, INK if map_index == self.map_index else WHITE)
            self.screen.blit(label,
                             (card.centerx - label.get_width() // 2,
                              card.centery - label.get_height() // 2))
        record = self.small_font.render(f"Best round: {self.high_score}", True, INK)
        self.screen.blit(record, (WIDTH - record.get_width() - 24, 330))

        difficulty_names = ["Easy", "Normal", "Hard"]
        for index, name in enumerate(difficulty_names):
            card = pygame.Rect(40 + index * 150, 330, 140, 44)
            card_color = GOLD if self.difficulty == name else (55, 120, 145)
            pygame.draw.rect(self.screen, card_color, card, border_radius=10)
            pygame.draw.rect(self.screen, INK, card, 3, border_radius=10)
            label = self.small_font.render(name, True, INK if self.difficulty == name else WHITE)
            self.screen.blit(label,
                             (card.centerx - label.get_width() // 2,
                              card.centery - label.get_height() // 2))
        dock_hint = self.small_font.render(
            "Browse towers and track your harbor collection", True, INK)
        self.screen.blit(
            dock_hint,
            (WIDTH // 2 - dock_hint.get_width() // 2, 474))

    def draw_dock(self):
        """Show tower information and saved collection progress."""
        self.screen.fill(SKY)
        pygame.draw.rect(self.screen, OCEAN, (0, 420, WIDTH, HEIGHT - 420))
        pygame.draw.rect(self.screen, SAND, (0, 412, WIDTH, 18))

        title = self.big_font.render("Harbor Dock", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 52)))
        subtitle = self.small_font.render(
            "Tower workshop and collection", True, INK)
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 91)))
        self.dock_back_button.draw(self.screen, self.small_font)

        tower_specs = [
            ("Net Tower", "$50", "Damage 12 | Range 115 | Fire 1.3/sec",
             "Fast shots briefly slow targets.", (44, 112, 145)),
            ("Trap Tower", "$100", "Damage 22 | Range 82 | Fire 0.9/sec",
             "Short range with heavy splash damage.", (98, 73, 103)),
            ("Lighthouse", "$500", "Range 180 | Fire 1.1/sec",
             "Deals 65 damage to ships; 4 to other enemies.", (255, 205, 82)),
            ("Trident Cannon", "$2500", "Damage 220 | Range 220 | Fire 1.8/sec",
             "Powerful hit that splashes nearby enemies.", (35, 95, 155)),
        ]
        for index, (name, cost, stats, role, color) in enumerate(tower_specs):
            column = index % 2
            row = index // 2
            x = 35 + column * 610
            y = 116 + row * 145
            card = pygame.Rect(x, y, 590, 134)
            pygame.draw.rect(self.screen, (245, 250, 252), card, border_radius=14)
            pygame.draw.rect(self.screen, color, card, 4, border_radius=14)
            badge = pygame.Rect(x + 16, y + 16, 110, 102)
            pygame.draw.rect(self.screen, color, badge, border_radius=12)
            badge_text = self.small_font.render(
                ["NET", "TRAP", "LIGHT", "TRIDENT"][index], True, WHITE)
            self.screen.blit(
                badge_text, badge_text.get_rect(center=badge.center))
            heading = self.font.render(name, True, INK)
            self.screen.blit(heading, (x + 145, y + 12))
            cost_text = self.small_font.render(f"Cost: {cost}", True, INK)
            self.screen.blit(cost_text, (x + 445, y + 17))
            stats_text = self.small_font.render(stats, True, INK)
            self.screen.blit(stats_text, (x + 145, y + 47))
            role_text = self.small_font.render(role, True, INK)
            self.screen.blit(role_text, (x + 145, y + 72))
            upgrade_text = self.small_font.render(
                "Upgrade paths: Power (damage) or Rapid (fire rate)",
                True, (55, 95, 115))
            self.screen.blit(upgrade_text, (x + 145, y + 98))

        collection = pygame.Rect(35, 420, 330, 270)
        pygame.draw.rect(self.screen, SHOP, collection, border_radius=14)
        pygame.draw.rect(self.screen, INK, collection, 3, border_radius=14)
        collection_title = self.font.render("Collection", True, WHITE)
        self.screen.blit(collection_title, (55, 436))
        today = (getattr(self, "daily_catches", 0)
                 if getattr(self, "daily_date", "") == date.today().isoformat()
                 else 0)
        stats = [
            f"Total catches: {getattr(self, 'catch_total', 0)}",
            f"Best round: {getattr(self, 'high_score', 0)}",
            f"Today's catches: {today}",
            f"Achievements: {len(getattr(self, 'achievements', set()))}/3",
            f"Maps unlocked: {sum(self.map_is_unlocked(i) for i in range(len(self.map_names)))}/8",
        ]
        for index, text in enumerate(stats):
            stat_text = self.small_font.render(text, True, WHITE)
            self.screen.blit(stat_text, (55, 476 + index * 34))

        progress = pygame.Rect(385, 420, 860, 270)
        pygame.draw.rect(self.screen, (245, 250, 252), progress, border_radius=14)
        pygame.draw.rect(self.screen, INK, progress, 3, border_radius=14)
        achievements_title = self.font.render("Achievements", True, INK)
        self.screen.blit(achievements_title, (410, 436))
        achievement_names = (
            "Net Rookie", "Shark Hunter", "Ocean Defender")
        unlocked = getattr(self, "achievements", set())
        for index, name in enumerate(achievement_names):
            status = "Unlocked" if name in unlocked else "Locked"
            color = GREEN if name in unlocked else (105, 120, 130)
            item = self.small_font.render(f"{name} - {status}", True, color)
            self.screen.blit(item, (410, 480 + index * 34))

        maps_title = self.font.render("Maps", True, INK)
        self.screen.blit(maps_title, (820, 436))
        for index, name in enumerate(self.map_names):
            column = index // 4
            row = index % 4
            is_unlocked = self.map_is_unlocked(index)
            color = (37, 118, 91) if is_unlocked else (105, 120, 130)
            status = "Ready" if is_unlocked else f"Round {self.map_unlock_rounds[index]}"
            map_text = self.small_font.render(
                f"{name} - {status}", True, color)
            self.screen.blit(map_text, (820 + column * 205, 480 + row * 42))

    def map_is_unlocked(self, map_index):
        return self.high_score >= self.map_unlock_rounds[map_index]

    def draw_gameover(self):
        """Draw the game-over screen and prompt for return to the title."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 35, 55, 220))
        self.screen.blit(overlay, (0, 0))

        title = self.big_font.render("Game Over", True, RED)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 250))
        reached = self.font.render(f"You reached round {self.round_number}", True, WHITE)
        self.screen.blit(reached,
                         (WIDTH // 2 - reached.get_width() // 2, 330))
        prompt = self.font.render("Click to return to title", True, GOLD)
        self.screen.blit(prompt,
                         (WIDTH // 2 - prompt.get_width() // 2, 410))

    def draw_win(self):
        """Draw the victory screen and prompt for a new game."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 70, 80, 220))
        self.screen.blit(overlay, (0, 0))

        title = self.big_font.render("You Win!", True, GOLD)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 250))
        complete = self.font.render("Round 100 conquered!", True, WHITE)
        self.screen.blit(complete,
                         (WIDTH // 2 - complete.get_width() // 2, 330))
        prompt = self.font.render("Click to restart", True, (255, 230, 150))
        self.screen.blit(prompt,
                         (WIDTH // 2 - prompt.get_width() // 2, 410))

    def draw_tutorial(self):
        """Draw a short tutorial for buying, placing, starting, and upgrading towers."""
        if not self.show_tutorial or self.state != "playing":
            return

        steps = [
            "1. Click a tower in the shop.",
            "2. Click open water to place it.",
            "3. Click Start Round.",
            "4. Select and upgrade a tower.",
        ]
        overlay = pygame.Surface((540, 74), pygame.SRCALPHA)
        overlay.fill((20, 48, 70, 220))
        self.screen.blit(overlay, (230, 610))
        text = self.small_font.render(steps[min(self.tutorial_step, len(steps) - 1)], True, WHITE)
        self.screen.blit(text, (250, 635))

    def draw_effects(self):
        for effect in self.effects:
            fade = max(0.0, min(1.0, effect["life"] / effect["max_life"]))
            if effect["kind"] == "splash":
                pygame.draw.circle(
                    self.screen, effect["color"],
                    (int(effect["x"]), int(effect["y"])),
                    max(1, int(effect["radius"])),
                    max(1, int(5 * fade)),
                )
                continue
            if effect["kind"] == "bubble":
                color = tuple(int(component * fade) for component in effect["color"])
                pygame.draw.circle(
                    self.screen, color,
                    (int(effect["x"]), int(effect["y"])),
                    max(1, int(effect["radius"])),
                    2,
                )
                continue
            alpha = int(255 * fade)
            text = self.small_font.render(effect["text"], True, effect["color"])
            text.set_alpha(alpha)
            self.screen.blit(
                text, (int(effect["x"] - text.get_width() / 2), int(effect["y"])))

    def draw_boss_warning(self):
        if self.state != "playing" or self.boss_warning_timer <= 0:
            return
        warning = pygame.Rect(PLAY_WIDTH // 2 - 270, 280, 540, 58)
        pygame.draw.rect(self.screen, (95, 35, 45), warning, border_radius=12)
        pygame.draw.rect(self.screen, GOLD, warning, 3, border_radius=12)
        text = self.font.render(
            f"BOSS INCOMING: {self.boss_warning_text}", True, WHITE)
        self.screen.blit(text, text.get_rect(center=warning.center))

    def draw(self):
        """Render the current state."""
        if self.state == "title":
            self.draw_title()
        elif self.state == "dock":
            self.draw_dock()
        elif self.state == "gameover":
            self.draw_route()
            self.draw_hud()
            self.draw_shop()
            for tower in self.towers:
                tower.draw(self.screen, tower is self.selected_tower)
            for shark in self.sharks:
                shark.draw(self.screen, self.animation_time)
            for net in self.nets:
                net.draw(self.screen)
            self.draw_gameover()
        elif self.state == "win":
            self.draw_route()
            self.draw_hud()
            self.draw_shop()
            for tower in self.towers:
                tower.draw(self.screen, tower is self.selected_tower)
            for net in self.nets:
                net.draw(self.screen)
            for shark in self.sharks:
                shark.draw(self.screen, self.animation_time)

            self.draw_win()
        else:
            self.draw_route()
            self.draw_hud()
            self.draw_shop()
            for tower in self.towers:
                tower.draw(self.screen, tower is self.selected_tower)
            for net in self.nets:
                net.draw(self.screen)
            for shark in self.sharks:
                shark.draw(self.screen, self.animation_time)

            self.draw_tutorial()

        # Draw visible Pause/Mute controls and a paused overlay in the play state.
        if self.state == "playing":
            self.pause_button.text = "Resume" if self.paused else "Pause"
            self.mute_button.text = "Unmute" if self.muted else "Mute"
            self.pause_button.draw(self.screen, self.small_font)
            self.mute_button.draw(self.screen, self.small_font)

            if self.paused:
                overlay = pygame.Surface((PLAY_WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((10, 30, 50, 150))
                self.screen.blit(overlay, (0, 0))
                paused_text = self.big_font.render("Paused", True, WHITE)
                self.screen.blit(paused_text,
                                 (PLAY_WIDTH // 2 - paused_text.get_width() // 2, 300))

            if self.buying_tower:
                mouse_x, mouse_y = self.mouse_game_position()
                valid = self.position_is_available((mouse_x, mouse_y))
                ranges = {"net": 115, "trap": 82, "lighthouse": 180, "trident": 220}
                tower_range = ranges.get(self.buying_tower_type, 115)
                placement_color = GREEN if valid else RED
                pygame.draw.circle(
                    self.screen, (170, 225, 255),
                    (mouse_x, mouse_y), tower_range, 2)
                pygame.draw.circle(
                    self.screen, placement_color,
                    (mouse_x, mouse_y), 24, 3)
                pygame.draw.circle(
                    self.screen, placement_color,
                    (mouse_x, mouse_y), 4)

        self.draw_boss_warning()
        self.draw_effects()

    def run(self):
        """Run the main loop until the window is closed."""
        while True:
            dt = min(self.clock.tick(FPS) / 1000, 0.05)
            for event in pygame.event.get():
                self.handle_event(event)

            self.update(dt)
            self.draw()
            window_width, window_height = self.display.get_size()
            scale = min(window_width / WIDTH, window_height / HEIGHT)
            scaled_size = (int(WIDTH * scale), int(HEIGHT * scale))
            scaled_surface = pygame.transform.smoothscale(self.screen, scaled_size)
            self.display.fill((0, 0, 0))
            self.display.blit(
                scaled_surface,
                ((window_width - scaled_size[0]) // 2,
                 (window_height - scaled_size[1]) // 2),
            )
            pygame.display.flip()

    def handle_event(self, event):
        """Dispatch mouse, keyboard, and window events."""
        if event.type == pygame.QUIT:
            self.save_high_score()
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                self.paused = not self.paused
                self.pause_button.text = "Resume" if self.paused else "Pause"
            elif event.key == pygame.K_ESCAPE and self.state == "dock":
                self.state = "title"
            elif event.key == pygame.K_m:
                self.toggle_mute()
            elif event.key == pygame.K_F11:
                self.toggle_fullscreen()
            elif event.key == pygame.K_ESCAPE and self.buying_tower:
                self.buying_tower = False
                self.buying_tower_type = None
            elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.set_game_speed(event.key - pygame.K_0)
            return

        if event.type != pygame.MOUSEBUTTONDOWN:
            return

        if event.button == 3 and self.buying_tower:
            self.buying_tower = False
            self.buying_tower_type = None
            return

        if event.button != 1:
            return

        pos = self.screen_to_game(event.pos)
        if self.state == "dock":
            if self.dock_back_button.contains(pos):
                self.state = "title"
        elif self.state == "title":
            for index, name in enumerate(["Easy", "Normal", "Hard"]):
                if pygame.Rect(40 + index * 150, 330, 140, 44).collidepoint(pos):
                    self.difficulty = name
                    break

            for map_index in range(len(self.map_names)):
                column = map_index % 4
                row = map_index // 4
                x = 290 + column * 175
                y = 520 + row * 74
                if (pygame.Rect(x, y, 150, 54).collidepoint(pos)
                        and self.map_is_unlocked(map_index)):
                    self.map_index = map_index
                    self.route = self.routes[self.map_index]
                    break
            if self.dock_button.contains(pos):
                self.state = "dock"
            elif self.play_button.contains(pos):
                self.state = "playing"
        elif self.state in ("gameover", "win"):
            self.save_high_score()
            self.reset_game()
            self.state = "title"
        else:
            self.handle_play_click(pos)

    def position_is_available(self, pos):
        """Return whether a tower can be placed at this position."""
        x, y = pos

        # Keep towers clear of the Start, Upgrade, and Tower Stats areas.
        left_controls = pygame.Rect(15, 78, 400, 188)
        if left_controls.collidepoint(pos):
            return False

        if (x < 0 or x >= SHOP_X or y < TOP_HEIGHT or y >= HEIGHT
                or self.point_on_path(pos)):
            return False

        return all(math.hypot(x - tower.x, y - tower.y) > 50
                   for tower in self.towers)

    def available_enemy_types(self, round_number):
        """Return enemy types available at the requested round."""
        if round_number <= 1:
            return [1]

        available_types = list(range(1, min(5, round_number) + 1))
        if round_number >= 6:
            available_types.extend(range(6, min(10, round_number) + 1))
        if round_number >= 11:
            available_types.extend(range(11, min(25, round_number) + 1))
        if round_number >= 26:
            available_types.extend(range(26, min(49, round_number) + 1))
        if round_number >= 51:
            available_types.extend(range(50, min(100, round_number) + 1))
        return available_types

    def register_catch(self):
        """Update catch achievements and daily challenge progress."""
        today = date.today().isoformat()
        if self.daily_date != today:
            self.daily_date = today
            self.daily_catches = 0
        self.daily_catches += 1

        catch_total = getattr(self, "catch_total", 0) + 1
        self.catch_total = catch_total
        if catch_total >= 10:
            self.achievements.add("Net Rookie")
        if catch_total >= 50:
            self.achievements.add("Shark Hunter")
        if catch_total >= 100:
            self.achievements.add("Ocean Defender")


class LighthouseBeam:
    """A short-lived light beam fired by a lighthouse tower."""

    def __init__(self, x, y, target, ship_damage):
        self.x = x
        self.y = y
        self.target = target
        self.ship_damage = ship_damage
        self.life = 0.12
        self.dead = False
        self.hit = False
        self.impact_position = None
        self.impact_color = (255, 248, 170)

    def update(self, dt: float):
        """Apply lighthouse damage once, with a large bonus against ships."""
        if self.dead:
            return
        if not self.hit:
            damage = self.ship_damage if getattr(self.target, "is_ship", False) else 4
            self.target.take_damage(damage)
            self.impact_position = (self.target.x, self.target.y)
            self.hit = True
        self.life -= dt
        if self.life <= 0:
            self.dead = True

    def draw(self, surface):
        pygame.draw.line(surface, (255, 248, 170),
                         (int(self.x), int(self.y)),
                         (int(self.target.x), int(self.target.y)), 5)


class Trident:
    """A powerful high-speed trident projectile."""

    def __init__(self, x, y, target, damage, sharks):
        self.x = x
        self.y = y
        self.target = target
        self.damage = damage
        self.sharks = sharks
        self.speed = 700
        self.dead = False
        self.impact_position = None
        self.impact_color = (120, 205, 255)

    def update(self, dt: float):
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        if distance < 18:
            self.target.take_damage(self.damage)
            for shark in self.sharks:
                if shark is not self.target and math.hypot(
                        shark.x - self.target.x, shark.y - self.target.y) <= 58:
                    shark.take_damage(self.damage * 0.25)
            self.impact_position = (self.target.x, self.target.y)
            self.dead = True
            return

        if distance:
            self.x += dx / distance * self.speed * dt
            self.y += dy / distance * self.speed * dt

    def draw(self, surface):
        x, y = int(self.x), int(self.y)
        pygame.draw.line(surface, (220, 245, 255), (x - 12, y), (x + 12, y), 4)
        pygame.draw.line(surface, GOLD, (x + 12, y), (x + 21, y - 7), 3)
        pygame.draw.line(surface, GOLD, (x + 12, y), (x + 21, y + 7), 3)


if __name__ == "__main__":
    SharkTD().run()
