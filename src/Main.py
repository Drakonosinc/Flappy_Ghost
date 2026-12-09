import importlib
import sys
import pygame
from Entities import Player
from Game.Flappy_Ghost import Game
from pyforgeai import genetic_algorithm, save_model


def _evaluate_flappy_population(game, population):
    if len(game.players) != len(population):
        game.players = [
            Player(100, 100, 40, 40, animator=game.build_ghost_animator())
            for _ in range(len(population))
        ]
    game.models = list(population)
    scores = game.run_with_models()
    return [float(s) for s in scores] if isinstance(scores, (list, tuple)) else [float(scores) for _ in population]


if __name__ == "__main__":
    game = Game()
    while not game.exit:
        game.run()
        if game.exit:
            break
        game.game_over = False
        use_tf = bool(game.config.config_AI.get("type_model", {}).get("Tensorflow", False))
        framework = "tensorflow" if use_tf else "pytorch"
        use_qlearning = bool(game.config.config_AI.get("type_training", {}).get("q-learning", False))

        match game.mode_game:
            case {"Training AI": True}:
                if use_qlearning:
                    ql_mod = importlib.import_module("AI.Q-learning")
                    best_model = ql_mod.train_dqn(
                        episodes=game.config.config_AI["generation_value"],
                        game=game,
                        framework=framework,
                        render=True,
                    )
                else:
                    best_model = genetic_algorithm(
                        batch_fitness_fn=lambda pop: _evaluate_flappy_population(game, pop),
                        type_model=framework,
                        input_size=len(game.ai_handler.get_state(game.players[0])),
                        output_size=1,
                        hidden_sizes=[128, 64],
                        activation="leaky_relu",
                        output_activation="tanh",
                        generations=game.config.config_AI["generation_value"],
                        population_size=game.config.config_AI["population_value"],
                        num_trials=game.config.config_AI["try_for_ai"],
                        stop_fn=lambda: bool(getattr(game, "exit", False)) or game.main == 0,
                        on_generation_fn=lambda g: setattr(game, "generation", g),
                    )
                if best_model is not None:
                    if game.models:
                        game.models[0] = best_model
                    else:
                        game.models = [best_model]
                    if game.config.config_AI["model_save"]:
                        game.load_AI()
                        save_model(best_model, game.model_path)
                        game.load_AI()
                game.mode_game["Training AI"] = False
                if not game.exit:
                    game.main = 0
                    game.check_sounds()
            case {"Player": True} | {"AI": True}:
                game.run_with_models()
    pygame.quit()
    sys.exit()

