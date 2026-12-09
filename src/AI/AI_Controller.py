import torch
import numpy as np
from pyforgeai import is_pyforge_model, is_tf_model, is_torch_model, wrap_model


class AIHandler:
    def __init__(self, game):
        self.game = game
        self._adapter_cache: dict[int, tuple[object, object]] = {}

    def get_state(self, player):
        dist_to_tube_x = self.game.object2.x - player.rect.x
        dist_to_tube_y = player.rect.y - self.game.object2.y
        dist_to_tube_invert_y = player.rect.y - self.game.object3.y
        dist_to_tube_to_tube_invert_y = self.game.object3.y - self.game.object2.y
        return np.array(
            [
                player.rect.x,
                player.rect.y,
                self.game.object2.x,
                self.game.object2.y,
                self.game.object3.x,
                self.game.object3.y,
                self.game.object4.x,
                self.game.object4.y,
                self.game.object5.x,
                self.game.object5.y,
                dist_to_tube_x,
                dist_to_tube_y,
                dist_to_tube_invert_y,
                dist_to_tube_to_tube_invert_y,
                player.dy,
                self.game.speed_tubes,
            ],
            dtype=np.float32,
        )

    def _infer(self, model, state: np.ndarray) -> np.ndarray:
        if hasattr(model, "predict"):
            out = model.predict(state)
            return np.asarray(out, dtype=np.float32).reshape(-1)
        if is_pyforge_model(model) or is_tf_model(model) or is_torch_model(model):
            key = id(model)
            cached_model, adapter = self._adapter_cache.get(key, (None, None))
            if cached_model is not model:
                adapter = wrap_model(model)
                self._adapter_cache[key] = (model, adapter)
            out = adapter.predict(state)
            return np.asarray(out, dtype=np.float32).reshape(-1)
        with torch.no_grad():
            tensor_in = torch.tensor(state, dtype=torch.float32)
            out = model(tensor_in)
            if hasattr(out, "detach"):
                return out.detach().cpu().numpy().reshape(-1)
            return np.asarray(out, dtype=np.float32).reshape(-1)

    def AI_actions(self, player, action):
        arr = np.asarray(action, dtype=np.float32).reshape(-1)
        if arr.size >= 2:
            if int(np.argmax(arr)) == 1:
                player.jump(self.game.physics.jump_force, None)
        elif arr.size == 1:
            player.dy = float(arr[0]) * 10.0

    def actions_AI(self, models):
        def actions(player, model):
            state = self.get_state(player)
            action = self._infer(model, state)
            self.AI_actions(player, action)

        if isinstance(models, (list, tuple)):
            for player, model in zip(self.game.players, models):
                if player.active and model is not None:
                    actions(player, model)
        elif models is not None:
            actions(self.game.players[0], models)

    def get_reward(self, reward: list) -> list:
        for player in self.game.players:
            reward.append(player.reward)
            player.reward = 0
            player.reset()
        return reward
