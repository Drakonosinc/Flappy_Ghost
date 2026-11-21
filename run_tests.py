import importlib
import os
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import pygame
from Game.Flappy_Ghost import Game
from pyforgeai import build_model, wrap_model


class TestFlappyGhostGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = Game()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.game.mode_game = {"Training AI": False, "Player": True, "AI": False}
        self.game.population()
        self.game.reset(True)
        self.game.main = -1

    def test_spritesheets_generated_on_disk(self):
        expected = [
            "flappy_ghost_idle_strip8.png",
            "flappy_ghost_flap_strip8.png",
            "flappy_ghost_hit_strip6.png",
            "tube_idle_strip8.png",
            "tube_invert_idle_strip8.png",
        ]
        for fname in expected:
            full = os.path.join(self.game.spritesheet_dir, fname)
            self.assertTrue(os.path.exists(full), f"Missing spritesheet: {fname}")
            surf = pygame.image.load(full)
            self.assertGreater(surf.get_width(), surf.get_height())

    def test_player_flap_and_fx_animations(self):
        p = self.game.players[0]
        jumped = p.jump(self.game.physics.jump_force, None)
        self.assertTrue(jumped)
        self.assertEqual(p.dy, self.game.physics.jump_force)
        self.assertEqual(p.animator.current_state, "flap")

        self.game.spawn_flap_fx(p)
        self.assertGreater(len(self.game.particles.particles), 0)

        p.trigger_hit()
        p.update_visuals(0.016)
        self.assertEqual(p.animator.current_state, "hit")
        self.assertGreater(len(p.trail.points), 0)

    def test_multiplayer_tube_pass_and_collision_fx(self):
        self.game.mode_game = {"Training AI": True, "Player": False, "AI": False}
        self.game.config.config_AI["population_value"] = 4
        self.game.population()
        self.game.tubes[0].rect.x = -105
        self.game.generator_tubes(
            self.game.screen,
            self.game.tubes,
            self.game.speed_tubes,
            self.game.space_tubes,
            self.game.height // 2,
            self.game.height,
            "object2",
            render=True,
        )
        # Every active player should have received the +5 tube pass reward and +0.5 score
        for p in self.game.players:
            self.assertAlmostEqual(p.scores, 0.5)
            self.assertGreaterEqual(p.reward, 5.0)
        self.assertGreater(len(self.game.shockwaves.rings), 0)

        # Trigger collision on player 0
        self.game.collision_handler.handle_collision(self.game.players[0])
        self.assertFalse(self.game.players[0].active)
        self.assertGreater(self.game.screen_shake.intensity, 0.0)

    def test_ai_state_and_pytorch_tensorflow_inference(self):
        p = self.game.players[0]
        state = self.game.ai_handler.get_state(p)
        self.assertEqual(state.shape, (16,))

        pt_model = wrap_model(build_model("Pytorch", 16, 1))
        tf_model = wrap_model(build_model("Tensorflow", 16, 1))

        self.game.ai_handler.actions_AI(pt_model)
        self.game.ai_handler.actions_AI(tf_model)

    def test_qlearning_env_and_visual_frame(self):
        ql_mod = importlib.import_module("AI.Q-learning")
        env = ql_mod.FlappyGhostEnv(game=self.game, render=False)
        state = env.reset()
        self.assertEqual(state.shape, (16,))
        next_state, reward, done = env.step(1)
        self.assertEqual(next_state.shape, (16,))
        self.assertIsInstance(reward, float)
        self.assertIsInstance(done, bool)

        # Verify visual frame renders cleanly
        self.game.draw()
        self.game.main_run()

    def test_menus_and_keys_menu_fix(self):
        # Verify KeysMenu change_keys and render work without AttributeError
        self.game.keys_menu.change_keys("key_jump", "Name_key1", self.game.keys_menu.buttons_keys["space_button"])
        self.game.keys_menu.render()

        # Verify Pause (3) -> Options (4) -> Back returns to 3
        btn_back = self.game.options_menu.buttons["back"]
        cb = btn_back.commands[0]
        self.game.main = 3
        self.game.change_mains({"main": 4, "fade_in": False})
        self.assertEqual(self.game.previous_menu, 3)
        cb()
        self.assertEqual(self.game.main, 3)

        # Render all 8 retro-modern menus
        for menu_id in range(8):
            self.game.main = menu_id
            self.game.draw_interfaces()

    def test_multi_model_swarm_leader_live_neural_network(self):
        self.game.mode_game = {"Training AI": True, "Player": False, "AI": False}
        self.game.config.config_AI["population_value"] = 4
        self.game.population()
        self.game.main = -1
        self.game.models = [build_model("Pytorch", 16, 1, hidden_sizes=[64, 32]) for _ in range(4)]

        # Give ghost #2 the highest reward so it becomes the active Leader
        self.game.players[2].reward = 25.0
        self.game.type_mode()

        leader_idx, leader_p, leader_m, alive_count, total_count, blended_acts = self.game._resolve_leader_and_swarm()
        self.assertEqual(leader_idx, 2)
        self.assertIs(leader_p, self.game.players[2])
        self.assertIs(leader_m, self.game.models[2])
        self.assertEqual(alive_count, 4)
        self.assertEqual(total_count, 4)
        self.assertEqual([len(layer) for layer in blended_acts], [16, 64, 32, 1])

        # When ghost #2 dies, leader must hot-swap to the next best alive ghost
        self.game.players[2].active = False
        self.game.players[1].reward = 15.0
        leader_idx2, _, _, alive_count2, _, _ = self.game._resolve_leader_and_swarm()
        self.assertEqual(leader_idx2, 1)
        self.assertEqual(alive_count2, 3)

        self.game.draw()
        self.game.main_run()


if __name__ == "__main__":
    unittest.main(verbosity=2)
