import numpy as np
from Game.Flappy_Ghost import Game as FlappyGhost
from AI.AI_Controller import AIHandler
from pyforgeai import IEnvironment, QLearningTrainer, save_model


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
    trainer = QLearningTrainer(
        env=env,
        episodes=episodes,
        framework=framework,
        stop_fn=lambda: bool(getattr(env.game, "exit", False)),
        on_episode_fn=lambda ep, _r, _e: setattr(env.game, "generation", ep),
    )
    return trainer.train()


if __name__ == "__main__":
    model = train_dqn(episodes=50, render=False)
    save_model(model, None, "qlearning_flappy_ghost.pth")
