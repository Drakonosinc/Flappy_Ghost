import numpy as np
from Game.Flappy_Ghost import Game as FlappyGhost
from AI.AI_Controller import AIHandler
from pyforgeai import IEnvironment, ITrainingCallback, QLearningTrainer, save_model


class _SyncModelHUDCallback(ITrainingCallback):
    """Keeps game.models pointed at the live DQN policy network for the HUD overlay."""

    def __init__(self, game: FlappyGhost | None):
        self.game = game

    def on_training_start(self, trainer) -> None:
        if self.game is not None and getattr(trainer, "agent", None) is not None:
            self.game.models = [trainer.agent.policy_net]


class FlappyGhostEnv(IEnvironment):
    """Gym-like IEnvironment wrapper for Flappy_Ghost."""

    def __init__(self, game: FlappyGhost | None = None, render: bool = False):
        self.game = game if game is not None else FlappyGhost()
        self.handler = AIHandler(self.game)
        self.prev_reward = 0.0
        self.render_mode = render
        self._steps = 0

    @property
    def state_size(self) -> int:
        return 16

    @property
    def action_size(self) -> int:
        return 2

    @property
    def action_space(self) -> int:
        return 2

    def reset(self) -> np.ndarray:
        self.game.reset(True)
        self.game.players[0].reset()
        self.game.players[0].reward = 0
        self.prev_reward = 0.0
        self._steps = 0
        return self.handler.get_state(self.game.players[0])

    def step(self, action: int) -> tuple[np.ndarray, float, bool]:
        self._steps += 1
        player = self.game.players[0]
        if int(action) == 1:
            if player.jump(self.game.physics.jump_force, None):
                self.game.spawn_flap_fx(player)

        self.game.update(player)
        if self.render_mode and self.game.main == -1:
            self.game.draw()
            self.game.draw_players(player)
            self.game.creates_tubes(render=True)
            self.game.particles.draw(self.game.screen, offset=self.game._shake_offset)
            self.game.shockwaves.draw(self.game.screen, offset=self.game._shake_offset)
            self.game.draw_generation()
            self.game.item_repeat_run()
        else:
            self.game.creates_tubes(render=False)

        state = self.handler.get_state(player)
        curr_reward = float(player.reward)
        reward = curr_reward - self.prev_reward
        self.prev_reward = curr_reward
        done = (not player.active) or (self._steps >= 1500) or bool(getattr(self.game, "exit", False))
        return state, reward, done


def train_dqn(
    episodes: int = 100,
    game: FlappyGhost | None = None,
    framework: str = "pytorch",
    render: bool = True,
):
    env = FlappyGhostEnv(game=game, render=render)
    q_cfg = env.game.config.config_AI.get("q_learning", {}) if env.game is not None else {}
    trainer = QLearningTrainer(
        env=env,
        type_model=framework,
        episodes=episodes,
        lr=float(q_cfg.get("learning_rate", 0.001)),
        gamma=float(q_cfg.get("gamma", 0.99)),
        epsilon_start=float(q_cfg.get("epsilon_start", 1.0)),
        epsilon_end=float(q_cfg.get("epsilon_end", 0.01)),
        epsilon_decay=float(q_cfg.get("epsilon_decay", 0.995)),
        memory_size=int(q_cfg.get("memory_size", 10000)),
        batch_size=int(q_cfg.get("batch_size", 32)),
        target_update=int(q_cfg.get("target_update", 100)),
        callbacks=[_SyncModelHUDCallback(env.game)],
        stop_fn=lambda: bool(getattr(env.game, "exit", False)) or (render and getattr(env.game, "main", -1) == 0),
        on_episode_fn=lambda ep, _r, _e: setattr(env.game, "generation", ep),
    )
    return trainer.train()


if __name__ == "__main__":
    model = train_dqn(episodes=50, render=False)
    save_model(model, "qlearning_flappy_ghost.pyforge")
