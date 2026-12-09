from Loaders.Load_elements import *
from pyforgeui import *
from .Menus import *
class interface(load_elements,BaseMenu):
    def __init__(self):
        load_elements.__init__(self)
        BaseMenu.__init__(self,self)
        self.main=0 #-1=game, 0=menu, 1=game over, 2=game menu, 3=pausa, 4=options, 5=visuals, 6=menu keys, 7=sound menu
        self.mode_game={"Training AI":False,"Player":True,"AI":False}
        self.initialize_menus()
    def initialize_menus(self):
        self.main_menu = MainMenu(self)
        self.game_over_menu = GameOver(self)
        self.game_mode_menu = GameMode(self)
        self.pause_menu = Pause(self)
        self.options_menu = OptionsMenu(self)
        self.visuals_menu = VisualsMenu(self)
        self.keys_menu = KeysMenu(self)
        self.sounds_menu = SoundsMenu(self)
    def play_music(self):
        self.check_sounds()
        self.sound_back.set_volume(0.5)
    def _get_active_menu(self):
        menu_routes = {
            0: self.main_menu,
            1: self.game_over_menu,
            2: self.game_mode_menu,
            3: self.pause_menu,
            4: self.options_menu,
            5: self.visuals_menu,
            6: self.keys_menu,
            7: self.sounds_menu,
        }
        return menu_routes.get(self.main)

    def handle_interface_event(self, event) -> bool:
        active = self._get_active_menu()
        if active is not None:
            return active.handle_event(event)
        return False

    def draw_interfaces(self):
        active = self._get_active_menu()
        if active is not None:
            active.render()
        self.draw_generation()
    def draw_buttons(self):
        self.button_factory_f2_5 = ElementsFactory({"screen": self.screen,"font": self.font2_5,"hover_color": self.GOLDEN,"sound_hover": self.sound_buttonletters,"sound_touch": self.sound_touchletters})
        self.main_menu.setup_buttons()
        self.game_over_menu.setup_buttons()
        self.game_mode_menu.setup_buttons()
        self.pause_menu.setup_buttons()
        self.options_menu.setup_buttons()
        self.visuals_menu.setup_buttons()
        self.keys_menu.setup_buttons()
        self.sounds_menu.setup_buttons()
    def _resolve_leader_and_swarm(self):
        players = getattr(self, "players", [])
        if self.mode_game.get("AI"):
            p0 = players[0] if players else None
            m0 = getattr(self, "model_training", None)
            if m0 is not None and hasattr(m0, "get_internal_model"):
                m0 = m0.get_internal_model()
            acts = getattr(m0, "layer_activations", None) if m0 is not None else None
            return 0, p0, m0, (1 if (p0 and p0.active) else 0), max(1, len(players)), acts

        models = getattr(self, "models", None)
        if isinstance(models, (list, tuple)) and len(models) > 0:
            total_count = max(len(players), len(models))
            alive_pairs = [
                (idx, p, m.get_internal_model() if hasattr(m, "get_internal_model") else m)
                for idx, (p, m) in enumerate(zip(players, models))
                if p.active and m is not None
            ]
            alive_count = len(alive_pairs)
            if alive_pairs:
                leader_idx, leader_p, leader_m = max(
                    alive_pairs,
                    key=lambda item: (float(getattr(item[1], "reward", 0.0)), float(getattr(item[1], "scores", 0.0)), -item[0]),
                )
            else:
                first_m = models[0]
                if hasattr(first_m, "get_internal_model"):
                    first_m = first_m.get_internal_model()
                leader_idx, leader_p, leader_m = 0, (players[0] if players else None), first_m

            leader_acts = getattr(leader_m, "layer_activations", None) if leader_m is not None else None
            if leader_acts is not None and alive_count > 1:
                blended = []
                all_acts = [
                    getattr(m, "layer_activations", None)
                    for _, _, m in alive_pairs
                    if getattr(m, "layer_activations", None) is not None
                ]
                for l_idx, l_vec in enumerate(leader_acts):
                    if len(all_acts) > 1:
                        layer_stack = [a[l_idx] for a in all_acts if l_idx < len(a) and len(a[l_idx]) == len(l_vec)]
                        if len(layer_stack) > 1:
                            mean_vec = [sum(col) / len(layer_stack) for col in zip(*layer_stack)]
                            blended.append([0.75 * float(lv) + 0.25 * float(mv) for lv, mv in zip(l_vec, mean_vec)])
                        else:
                            blended.append(list(l_vec))
                    else:
                        blended.append(list(l_vec))
                return leader_idx, leader_p, leader_m, alive_count, total_count, blended
            return leader_idx, leader_p, leader_m, alive_count, total_count, leader_acts

        raw_m = models if models is not None and not isinstance(models, (list, tuple)) else getattr(self, "model_training", None)
        if raw_m is not None and hasattr(raw_m, "get_internal_model"):
            raw_m = raw_m.get_internal_model()
        p0 = players[0] if players else None
        acts = getattr(raw_m, "layer_activations", None) if raw_m is not None else None
        return 0, p0, raw_m, (1 if (p0 and p0.active) else 0), max(1, len(players)), acts

    def draw_live_network_background(self):
        if self.main != -1 or not (self.mode_game.get("Training AI") or self.mode_game.get("AI")):
            return
        _, _, raw_model, _, _, layer_activations = self._resolve_leader_and_swarm()
        layers_sizes = None
        if raw_model is not None:
            in_sz = getattr(raw_model, "input_size", None)
            hid_sz = getattr(raw_model, "hidden_sizes", None)
            out_sz = getattr(raw_model, "output_size", None)
            if in_sz is not None and hid_sz is not None and out_sz is not None:
                layers_sizes = [int(in_sz), *[int(h) for h in hid_sz], int(out_sz)]
            else:
                try:
                    from pyforgeai import infer_architecture
                    _, inf_in, inf_out, inf_hid = infer_architecture(raw_model)
                    layers_sizes = [int(inf_in), *[int(h) for h in inf_hid], int(inf_out)]
                except Exception:
                    layers_sizes = None
        if not layers_sizes:
            is_ql = bool(self.config.config_AI.get("type_training", {}).get("q-learning", False))
            layers_sizes = [16, 128, 2 if is_ql else 1]

        net_rect = (125, 84, self.width - 250, self.height - 160)
        RetroVisualFX.draw_live_neural_network(
            self.screen,
            net_rect,
            layers_sizes=layers_sizes,
            layer_activations=layer_activations,
            accent_color=(56, 189, 248),
            secondary_color=(168, 85, 247),
            pulse_color=(255, 199, 51),
            opacity=105,
            show_frame=True,
            max_visible_neurons=8,
        )

    def draw_generation(self):
        if self.main == -1 and self.mode_game["Training AI"]:
            is_ql = bool(self.config.config_AI.get("type_training", {}).get("q-learning", False))
            label = f"Episode: {int(self.generation)}" if is_ql else f"Generation: {int(self.generation)}"
            self.draw_styled_label(self.font3_5, label, (35, 6), color=self.GOLDEN, glow_color=(56, 189, 248))
            leader_idx, _, _, alive_count, total_count, _ = self._resolve_leader_and_swarm()
            if total_count > 1:
                swarm_info = f"Alive: {alive_count}/{total_count}  |  Brain: Ghost #{leader_idx + 1}"
                self.draw_styled_label(self.font5_5, swarm_info, (35, 42), color=self.SKYBLUE, glow_color=(168, 85, 247))

    def check_sounds(self):
        self.sound_back_game.stop()
        self.sound_back.play(loops=-1) if self.sounds_menu.sound_type["value_menu"] else None

    def show_score(self, player):
        if self.main == -1 or self.main == 1:
            self.draw_styled_label(self.font5_5, f"Score: {int(player.scores)}", (35, self.height - 46), color=self.GOLDEN, glow_color=(56, 189, 248))