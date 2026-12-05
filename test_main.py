import tempfile
import unittest
from collections import Counter
from unittest.mock import Mock

import pygame

from main import BearTrap, Button, LighthouseBeam, Net, Shark, SharkTD, Tower, Trident


class GameProgressionTests(unittest.TestCase):
    def test_wave_compositions_are_previewable_and_valid(self):
        game = SharkTD.__new__(SharkTD)
        for round_number in range(1, 101):
            wave = game.build_wave(round_number)
            self.assertTrue(wave)
            self.assertLessEqual(sum(count for _, count in wave), 45)
            self.assertTrue(all(count > 0 for _, count in wave))
            self.assertTrue(all(
                enemy_type in game.available_enemy_types(round_number)
                for enemy_type, _ in wave
            ))

    def test_start_round_spawns_the_previewed_composition(self):
        game = SharkTD.__new__(SharkTD)
        game.round_active = False
        game.round_number = 0
        game.next_wave_composition = [(1, 3), (2, 2)]
        game.spawn_queue = []
        game.spawn_timer = 0
        game.show_tutorial = False
        game.advance_tutorial = Mock()
        game.play_effect = Mock()

        game.start_round()

        self.assertEqual(
            Counter(game.spawn_queue),
            Counter({(1, False): 3, (2, False): 2}),
        )

    def test_boss_wave_announces_and_queues_a_named_boss(self):
        game = SharkTD.__new__(SharkTD)
        game.round_active = False
        game.round_number = 9
        game.next_wave_composition = [(7, 1), (10, 1)]
        game.spawn_queue = []
        game.spawn_timer = 0
        game.show_tutorial = False
        game.advance_tutorial = Mock()
        game.play_effect = Mock()

        game.start_round()

        self.assertEqual(
            Counter(game.spawn_queue),
            Counter({(7, False): 1, (10, False): 1, (10, True): 1}),
        )
        self.assertEqual(SharkTD.boss_name_for_round(10), "The Great White")
        self.assertEqual(game.spawn_queue[0], (10, True))
        self.assertEqual(game.boss_warning_timer, 4.5)
        self.assertEqual(game.boss_warning_text, "The Great White")

    def test_boss_spawn_uses_difficulty_and_bonus_reward(self):
        game = SharkTD.__new__(SharkTD)
        game.round_number = 10
        game.spawn_queue = [(10, True)]
        game.route = [(0, 0), (1000, 0)]
        game.difficulty = "Normal"
        game.difficulty_presets = {
            "Normal": {
                "enemy_health": 1.0,
                "enemy_speed": 1.0,
                "reward": 1.0,
            },
        }
        game.sharks = []

        game.spawn_shark()

        self.assertEqual(len(game.sharks), 1)
        self.assertTrue(game.sharks[0].is_boss)
        self.assertEqual(game.sharks[0].enemy_name(), "The Great White")

    def test_boss_surge_is_timed_and_visible_in_state(self):
        boss = Shark(10, [(0, 0), (2000, 0)], True, "The Great White")
        boss.update(3.1)

        self.assertTrue(boss.boss_surging)
        self.assertEqual(
            boss.enemy_name(), "The Great White - Tidal Surge!")
        self.assertEqual(boss.max_health, (14 * 10 + 12) * 6)
        self.assertEqual(boss.reward, 5 * 10 * 3)

    def test_tower_upgrade_paths_have_distinct_tradeoffs(self):
        power_tower = Tower(100, 100)
        rapid_tower = Tower(100, 100)
        rapid_tower.toggle_upgrade_path()
        power_tower.upgrade()
        rapid_tower.upgrade()

        self.assertGreater(power_tower.damage, rapid_tower.damage)
        self.assertLess(rapid_tower.cooldown, power_tower.cooldown)

    def test_net_slow_and_trident_splash_are_applied(self):
        route = [(0, 0), (1000, 0)]
        target = Shark(1, route)
        target.x, target.y = 100, 100
        net = Net(target.x, target.y, target, 10)
        net.update(0)
        original_x = target.x
        target.update(0.5)
        self.assertLess(target.x - original_x, target.speed * 0.5)

        target.x, target.y = 200, 200
        neighbor = Shark(1, route)
        neighbor.x, neighbor.y = 220, 200
        distant = Shark(1, route)
        distant.x, distant.y = 400, 200
        target_health = target.health
        neighbor_health = neighbor.health
        distant_health = distant.health
        trident = Trident(
            target.x, target.y, target, 20, [target, neighbor, distant])
        trident.update(0)

        self.assertEqual(target.health, target_health - 20)
        self.assertEqual(neighbor.health, neighbor_health - 5)
        self.assertEqual(distant.health, distant_health)

    def test_tower_recoils_and_projectile_marks_impact(self):
        tower = Tower(100, 100)
        target = Shark(1, [(0, 0), (1000, 0)])
        target.x, target.y = 110, 90
        projectiles = []

        tower.update(0.1, [target], projectiles)
        self.assertGreater(tower.recoil, 0)
        self.assertEqual(len(projectiles), 1)

        projectiles[0].update(0)
        self.assertEqual(projectiles[0].impact_position, (110, 90))
        tower.update(0.05, [target], projectiles)
        self.assertLess(tower.recoil, 0.18)

    def test_traps_splash_and_lighthouse_specializes_against_ships(self):
        route = [(0, 0), (1000, 0)]
        target = Shark(1, route)
        target.x, target.y = 200, 200
        neighbor = Shark(1, route)
        neighbor.x, neighbor.y = 220, 200
        target_health = target.health
        neighbor_health = neighbor.health
        BearTrap(target.x, target.y, target, 20, [target, neighbor]).update(0)
        self.assertEqual(target.health, target_health - 20)
        self.assertEqual(neighbor.health, neighbor_health - 7)

        ship = Shark(11, route)
        ordinary_shark = Shark(1, route)
        ship_health = ship.health
        ordinary_health = ordinary_shark.health
        LighthouseBeam(0, 0, ship, 65).update(0)
        LighthouseBeam(0, 0, ordinary_shark, 65).update(0)
        self.assertEqual(ship.health, ship_health - 65)
        self.assertEqual(ordinary_shark.health, ordinary_health - 4)

    def test_enemy_speed_is_capped_for_late_waves(self):
        route = [(0, 0), (1000, 0)]
        self.assertEqual(Shark(1, route).speed, 51)
        self.assertEqual(Shark(100, route).speed, 150)

    def test_special_enemy_variants_have_distinct_abilities_and_preview_names(self):
        route = [(0, 0), (1000, 0)]
        speedy = Shark(5, route)
        regular = Shark(4, route)
        armored = Shark(15, route)
        splitter = Shark(26, route)

        self.assertGreater(speedy.speed, regular.speed)
        self.assertIn("Swift", speedy.enemy_name())
        armored.take_damage(100)
        self.assertEqual(armored.health, armored.max_health - 65)
        self.assertIn("Armored", armored.enemy_name())
        self.assertTrue(splitter.is_splitter)

        game = SharkTD.__new__(SharkTD)
        game.next_wave_composition = [(5, 1), (15, 2), (26, 1)]
        summary = game.wave_summary()
        self.assertIn("Swift Shark 5", summary)
        self.assertIn("Armored Ship 15", summary)
        self.assertIn("Splitter Monster 26", summary)

    def test_splitter_children_keep_the_wave_active(self):
        route = [(0, 0), (1000, 0)]
        splitter = Shark(26, route)
        splitter.health = 0
        game = SharkTD.__new__(SharkTD)
        game.paused = False
        game.state = "playing"
        game.game_speed = 1
        game.animation_time = 0
        game.boss_warning_timer = 0
        game.round_active = True
        game.spawn_queue = []
        game.spawn_timer = 0
        game.towers = []
        game.nets = []
        game.sharks = [splitter]
        game.effects = []
        game.health = 10
        game.money = 0
        game.add_effect = Mock()
        game.register_catch = Mock()
        game.add_splash_effect = Mock()
        game.add_bubble_burst = Mock()
        game.play_effect = Mock()

        game.update(0.1)

        self.assertEqual(len(game.sharks), 2)
        self.assertTrue(all(child.is_split_child for child in game.sharks))
        self.assertTrue(game.round_active)

    def test_speed_controls_cycle_and_scale_simulation_time(self):
        game = SharkTD.__new__(SharkTD)
        game.game_speed = 1
        game.speed_button = Mock()
        game.cycle_game_speed()
        self.assertEqual(game.game_speed, 2)
        self.assertEqual(game.speed_button.text, "Speed: 2x")
        game.cycle_game_speed()
        game.cycle_game_speed()
        self.assertEqual(game.game_speed, 1)

        shark = Shark(1, [(0, 0), (1000, 0)])
        game.paused = False
        game.state = "playing"
        game.boss_warning_timer = 0
        game.animation_time = 0
        game.round_active = False
        game.towers = []
        game.nets = []
        game.sharks = [shark]
        game.effects = []
        game.game_speed = 2
        game.update(0.1)

        self.assertAlmostEqual(shark.x, shark.speed * 0.2)
        self.assertAlmostEqual(game.animation_time, 0.2)

    def test_upgrade_map_unlock_and_fullscreen_coordinates(self):
        game = SharkTD.__new__(SharkTD)
        game.high_score = 19
        game.map_unlock_rounds = [0, 0, 0, 0, 10, 20, 30, 40]
        self.assertTrue(game.map_is_unlocked(4))
        self.assertFalse(game.map_is_unlocked(5))

        game.display = pygame.Surface((1600, 1200))
        self.assertEqual(game.screen_to_game((800, 600)), (640, 360))

    def test_dock_menu_opens_and_returns_to_title(self):
        game = SharkTD.__new__(SharkTD)
        game.display = pygame.Surface((1280, 720))
        game.state = "title"
        game.difficulty = "Normal"
        game.map_names = ["Harbor"]
        game.map_unlock_rounds = [0]
        game.high_score = 0
        game.map_index = 0
        game.routes = [[(0, 0), (100, 100)]]
        game.route = game.routes[0]
        game.dock_button = Button((660, 400, 250, 64), "Visit the Dock", "dock")
        game.dock_back_button = Button(
            (30, 28, 180, 52), "Back to Menu", "back")
        game.play_button = Button((370, 400, 250, 64), "Click to Play", "play")

        game.handle_event(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (785, 432)}))
        self.assertEqual(game.state, "dock")

        game.handle_event(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (120, 54)}))
        self.assertEqual(game.state, "title")

    def test_tutorial_advances_and_finishes(self):
        game = SharkTD.__new__(SharkTD)
        game.tutorial_step = 0
        game.show_tutorial = True
        game.advance_tutorial(1)
        self.assertEqual(game.tutorial_step, 1)
        game.advance_tutorial(4)
        self.assertFalse(game.show_tutorial)

    def test_progress_save_restores_catch_totals_and_achievements(self):
        with tempfile.TemporaryDirectory() as directory:
            path = f"{directory}\\save.json"
            game = SharkTD.__new__(SharkTD)
            game.save_path = path
            game.round_number = 17
            game.high_score = 12
            game.achievements = {"Net Rookie"}
            game.daily_catches = 8
            game.daily_date = "2026-12-05"
            game.catch_total = 42
            game.save_high_score()

            restored = SharkTD.__new__(SharkTD)
            restored.save_path = path
            self.assertEqual(restored.load_save(), 17)
            self.assertEqual(restored.catch_total, 42)
            self.assertEqual(restored.achievements, {"Net Rookie"})
            self.assertEqual(restored.daily_catches, 8)


if __name__ == "__main__":
    unittest.main()
