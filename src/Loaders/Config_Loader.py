import json
import os
from pygame.locals import K_SPACE


class Config:
    def __init__(self):
        self.base_dir = os.path.abspath(os.path.join(__file__, "../../.."))
        self.config_path = os.path.join(self.base_dir, "Config")

    def _normalize_ai_config(self):
        if not isinstance(self.config_AI, dict):
            self.config(AI=True)
            return
        genetic_cfg = self.config_AI.get("genetic", {})
        self.config_AI.setdefault("generation_value", genetic_cfg.get("generation_value", 100))
        self.config_AI.setdefault("population_value", genetic_cfg.get("population_value", 20))
        self.config_AI.setdefault("try_for_ai", genetic_cfg.get("try_for_ai", 3))
        self.config_AI.setdefault("model_save", genetic_cfg.get("model_save", False))

        tt = self.config_AI.get("type_training", {"genetic": True, "q-learning": False})
        if isinstance(tt, dict):
            is_gen = bool(tt.get("genetic", tt.get("Genetic", True)))
            self.config_AI["type_training"] = {"genetic": is_gen, "q-learning": not is_gen}
        else:
            self.config_AI["type_training"] = {"genetic": True, "q-learning": False}

        tm = self.config_AI.get("type_model", {"Pytorch": True, "Tensorflow": False})
        if isinstance(tm, dict):
            is_pt = bool(tm.get("Pytorch", True))
            self.config_AI["type_model"] = {"Pytorch": is_pt, "Tensorflow": not is_pt}
        else:
            self.config_AI["type_model"] = {"Pytorch": True, "Tensorflow": False}

    def load_config(self):
        try:
            self.config_path = os.path.join(self.base_dir, "Config")
            with open(os.path.join(self.config_path, "config.json"), "r", encoding="utf-8") as file:
                config = json.load(file)
            self.config_visuals = config["config_visuals"]
            self.config_keys = config["config_keys"]
            self.config_sounds = config["config_sounds"]
            self.config_AI = config["config_AI"]
            self._normalize_ai_config()
        except Exception:
            self.config(alls=True)
            self.save_config()

    def config(self, visuals=False, keys=False, sounds=False, AI=False, alls=False):
        if visuals or alls:
            self.config_visuals = {
                "background": ["bg.png", "bg_night.png"],
                "value_background": 0,
                "flyers": ["flappy_ghost.png"],
                "value_flyers": 0,
                "tubes": ["tube.png"],
                "value_tubes": 0,
            }
        if keys or alls:
            self.config_keys = {"key_jump": K_SPACE, "Name_key1": "SPACE"}
        if sounds or alls:
            self.config_sounds = {"sound_menu": True, "sound_game": True}
        if AI or alls:
            self.config_AI = {
                "generation_value": 100,
                "population_value": 20,
                "try_for_ai": 3,
                "model_save": False,
                "type_training": {"genetic": True, "q-learning": False},
                "type_model": {"Pytorch": True, "Tensorflow": False},
            }

    def save_config(self):
        self.config_path = os.path.join(self.base_dir, "Config")
        os.makedirs(self.config_path, exist_ok=True)
        config = {
            "config_visuals": self.config_visuals,
            "config_keys": self.config_keys,
            "config_sounds": self.config_sounds,
            "config_AI": self.config_AI,
        }
        with open(os.path.join(self.config_path, "config.json"), "w", encoding="utf-8") as file:
            json.dump(config, file, indent=4)
