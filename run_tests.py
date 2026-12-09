import importlib
import os
import sys
import tempfile
import unittest
import warnings

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import numpy as np
import pygame
from Game.Flappy_Ghost import Game
from pyforgeai import build_model, genetic_algorithm, inspect_checkpoint, load_model, save_model, wrap_model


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

    def test_load_ai_pyforge_and_legacy_pth_both_backends(self):
        orig_tm = dict(self.game.config.config_AI["type_model"])
        try:
            state = np.linspace(-1.0, 1.0, 16, dtype=np.float32)

            self.game.config.config_AI["type_model"] = {"Pytorch": True, "Tensorflow": False}
            self.game.load_AI()
            pt_model = self.game.model_training
            self.assertIsNotNone(pt_model)
            self.assertTrue(self.game.model_path.endswith(".pyforge"))

            self.game.config.config_AI["type_model"] = {"Pytorch": False, "Tensorflow": True}
            self.game.load_AI()
            tf_model = self.game.model_training
            self.assertIsNotNone(tf_model)

            out_pt = self.game.ai_handler._infer(pt_model, state)
            out_tf = self.game.ai_handler._infer(tf_model, state)
            self.assertEqual(out_pt.shape, (1,))
            self.assertEqual(out_tf.shape, (1,))
            self.assertLess(float(np.max(np.abs(out_pt - out_tf))), 1e-5)

            legacy_pth = os.path.join(self.game.config.base_dir, "AI", "best_model.pth")
            legacy_pt = self.game._load_legacy_fc_pth(legacy_pth, "pytorch")
            legacy_tf = self.game._load_legacy_fc_pth(legacy_pth, "tensorflow")
            self.assertIsNotNone(legacy_pt)
            self.assertIsNotNone(legacy_tf)
            out_legacy_pt = self.game.ai_handler._infer(legacy_pt, state)
            out_legacy_tf = self.game.ai_handler._infer(legacy_tf, state)
            self.assertLess(float(np.max(np.abs(out_legacy_pt - out_pt))), 1e-5)
            self.assertLess(float(np.max(np.abs(out_legacy_tf - out_tf))), 1e-5)
        finally:
            self.game.config.config_AI["type_model"] = orig_tm
            self.game.load_AI()

    def test_save_and_load_genetic_and_qlearning_models(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gen_model = build_model(
                "Pytorch",
                16,
                1,
                hidden_sizes=[128, 64],
                activation="leaky_relu",
                output_activation="tanh",
            )
            gen_path = os.path.join(tmpdir, "genetic_best.pyforge")
            self.assertTrue(save_model(gen_model, gen_path))
            self.assertEqual(inspect_checkpoint(gen_path)["architecture"]["output_size"], 1)
            loaded_gen_pt = load_model(gen_path, backend="pytorch", input_size=16)
            loaded_gen_tf = load_model(gen_path, backend="tensorflow", input_size=16)
            self.assertEqual(loaded_gen_pt.output_size, 1)
            self.assertEqual(loaded_gen_tf.output_size, 1)

            ql_model = build_model("Pytorch", 16, 2, hidden_sizes=[64, 64])
            ql_path = os.path.join(tmpdir, "qlearning_best.pyforge")
            self.assertTrue(save_model(ql_model, ql_path))
            self.assertEqual(inspect_checkpoint(ql_path)["architecture"]["output_size"], 2)
            loaded_ql_pt = load_model(ql_path, backend="pytorch", input_size=16)
            loaded_ql_tf = load_model(ql_path, backend="tensorflow", input_size=16)
            self.assertEqual(loaded_ql_pt.output_size, 2)
            self.assertEqual(loaded_ql_tf.output_size, 2)

    def test_genetic_and_qlearning_trainers_pytorch_and_tensorflow(self):
        ql_mod = importlib.import_module("AI.Q-learning")
        orig_tt = dict(self.game.config.config_AI["type_training"])
        orig_pop = self.game.config.config_AI["population_value"]
        try:
            # Q-learning selects 1 player even in Training AI mode
            self.game.mode_game = {"Training AI": True, "Player": False, "AI": False}
            self.game.config.config_AI["type_training"] = {"genetic": False, "q-learning": True}
            self.game.config.config_AI["population_value"] = 6
            self.game.population()
            self.assertEqual(len(self.game.players), 1)

            for fw in ("pytorch", "tensorflow"):
                self.game.models = []
                q_model = ql_mod.train_dqn(episodes=2, game=self.game, framework=fw, render=False)
                self.assertIsNotNone(q_model)
                self.assertTrue(len(self.game.models) == 1)

                g_model = genetic_algorithm(
                    batch_fitness_fn=lambda pop: [float(i + 1) for i in range(len(pop))],
                    type_model=fw,
                    input_size=16,
                    output_size=1,
                    hidden_sizes=[128, 64],
                    activation="leaky_relu",
                    output_activation="tanh",
                    generations=2,
                    population_size=4,
                    num_trials=1,
                    verbose=False,
                )
                self.assertIsNotNone(g_model)
                self.assertEqual(getattr(g_model, "output_activation_name", None), "tanh")
        finally:
            self.game.config.config_AI["type_training"] = orig_tt
            self.game.config.config_AI["population_value"] = orig_pop

    def test_ui_event_driven_clicks_without_warnings(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")

            # Main menu -> click PLAY -> menu 2
            self.game.main = 0
            self.game.draw_interfaces()
            play_btn = self.game.main_menu.buttons["play"]
            pos_play = play_btn.rect.center
            self.assertTrue(
                self.game.handle_interface_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos_play}))
            )
            self.assertTrue(
                self.game.handle_interface_event(pygame.event.Event(pygame.MOUSEBUTTONUP, {"button": 1, "pos": pos_play}))
            )
            self.assertEqual(self.game.main, 2)

            # GameMode -> click Training AI + scroll
            train_btn = self.game.game_mode_menu.buttons["training_ai"]
            pos_train = train_btn.rect.center
            self.game.handle_interface_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos_train}))
            self.game.handle_interface_event(pygame.event.Event(pygame.MOUSEBUTTONUP, {"button": 1, "pos": pos_train}))
            self.assertTrue(self.game.mode_game["Training AI"])
            self.game.draw_interfaces()
            self.game.handle_interface_event(pygame.event.Event(pygame.MOUSEWHEEL, {"x": 0, "y": -1}))

            # Keys menu -> click keybind button, press K_UP
            orig_keys = dict(self.game.config.config_keys)
            orig_utils_keys = dict(self.game.keys_menu.utils_keys)
            try:
                self.game.keys_menu.utils_keys["key_jump"] = False
                self.game.main = 6
                self.game.draw_interfaces()
                key_btn = self.game.keys_menu.buttons_keys["space_button"]
                pos_key = key_btn.rect.center
                self.game.handle_interface_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos_key}))
                self.game.handle_interface_event(pygame.event.Event(pygame.MOUSEBUTTONUP, {"button": 1, "pos": pos_key}))
                self.assertTrue(self.game.keys_menu.utils_keys["key_jump"])
                self.game.handle_interface_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_UP, "unicode": ""}))
                self.assertEqual(self.game.config.config_keys["key_jump"], pygame.K_UP)
                self.assertEqual(self.game.config.config_keys["Name_key1"], "UP")
            finally:
                self.game.config.config_keys = orig_keys
                self.game.keys_menu.utils_keys.update(orig_utils_keys)
                self.game.keys_menu.setup_buttons()

        ui_warnings = [
            w for w in caught
            if "pyforgeui" in (w.filename or "").lower()
            and issubclass(w.category, (DeprecationWarning, UserWarning))
        ]
        self.assertEqual(ui_warnings, [], f"Unexpected pyforgeui warnings: {[str(w.message) for w in ui_warnings]}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
