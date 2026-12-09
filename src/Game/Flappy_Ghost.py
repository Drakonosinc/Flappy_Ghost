import random
import pygame
from pygame import Rect
from pygame.locals import K_p, K_r
from pyforgefx import ParticleEmitter, ScreenShake, ShockwaveManager, StarfieldParallax
from Interface.Interface import *
from Entities import *
from Physics import *
from AI import *


class Game(interface):
    def __init__(self):
        super().__init__()
        self.load_AI()
        self.physics = PhysicsHandler()
        self.ai_handler = AIHandler(self)
        self.collision_handler = CollisionHandler(self)
        self.clock = pygame.time.Clock()
        self.FPS = 60
        self.time_delta = 1.0 / 60.0
        self.running = True
        self.game_over = False
        self.exit = False
        self.space_tubes = 200
        self.speed_tubes = 5
        self.generation = 0
        self.previous_menu = 0
        self.starfield = StarfieldParallax(width=self.width, height=self.height, num_stars=65)
        self.particles = ParticleEmitter()
        self.shockwaves = ShockwaveManager()
        self.screen_shake = ScreenShake()
        self._shake_offset = (0, 0)
        self.instances()
        self.population()
        self.objects()
        self.draw_buttons()
        self.play_music()

    def instances(self):
        self.x_position = [self.width + i * self.space_tubes for i in range(6)]
        self.tubes = [
            Tube(x, random.randint(self.height // 2, self.height), 0, 100, self.height // 2, self)
            for x in self.x_position
        ]
        self.tubes_invert = [
            Tube(x, random.randint(-self.height // 2, -100), 180, 100, self.height // 2, self)
            for x in self.x_position
        ]

    def population(self):
        is_qlearning = bool(self.config.config_AI.get("type_training", {}).get("q-learning", False))
        count = self.config.config_AI["population_value"] if (self.mode_game["Training AI"] and not is_qlearning) else 1
        self.players = [
            Player(100, 100, 40, 40, animator=self.build_ghost_animator())
            for _ in range(count)
        ]
        self.models = []

    def objects(self):
        self.object2 = Rect(0, 0, 0, 0)
        self.object3 = Rect(0, 0, 0, 0)
        self.object4 = Rect(0, 0, 0, 0)
        self.object5 = Rect(0, 0, 0, 0)

    def spawn_flap_fx(self, player):
        if len(self.players) <= 5 or player is self.players[0]:
            self.particles.emit_burst(
                x=player.rect.centerx - 10,
                y=player.rect.centery + 10,
                count=8,
                color=(135, 206, 250),
                secondary_color=(196, 181, 253),
                speed_range=(30.0, 95.0),
                life_range=(0.16, 0.36),
                size_range=(2.0, 4.0),
            )

    def spawn_hit_fx(self, player):
        if len(self.players) <= 5 or player is self.players[0]:
            cx, cy = player.rect.centerx, player.rect.centery
            self.particles.emit_burst(
                x=cx,
                y=cy,
                count=20,
                color=(244, 63, 94),
                secondary_color=(251, 191, 36),
                speed_range=(55.0, 180.0),
                life_range=(0.22, 0.5),
                size_range=(2.5, 5.5),
            )
            self.shockwaves.spawn(cx, cy, max_radius=46.0, speed=190.0, color=(244, 63, 94), width=3)
            self.screen_shake.trigger(intensity=8.0, duration=0.25)

    def update(self, player):
        if not player.isjumper:
            self.physics.apply_gravity(player)
        if player.rect.y <= -20:
            player.rect.y = -15
            player.dy = self.physics.gravity
        if player.rect.y >= self.height + 100:
            self.collision_handler.handle_collision(player, reward=-20)
        player.reward += 0.1

    def creates_tubes(self, render: bool = True):
        self.generator_tubes(
            self.screen,
            self.tubes,
            self.speed_tubes,
            self.space_tubes,
            self.height // 2,
            self.height,
            "object2",
            render=render,
        )
        self.generator_tubes(
            self.screen,
            self.tubes_invert,
            self.speed_tubes,
            self.space_tubes,
            -self.height // 2,
            -100,
            "object3",
            render=render,
        )

    def generator_tubes(
        self,
        screen,
        tubes,
        speed_tubes,
        space_tubes,
        height_init,
        height_finish,
        objects=None,
        render: bool = True,
    ):
        for tube in tubes:
            tube.move_tube_x(speed_tubes)
            tube.rect.topleft = (tube.rect.x, tube.rect.y)
            passed = False
            if tube.rect.x < -100:
                last_tube = max(tubes, key=lambda t: t.rect.x)
                tube.rect.x = last_tube.rect.x + space_tubes
                tube.rect.y = random.randint(height_init, height_finish)
                tube.rect.topleft = (tube.rect.x, tube.rect.y)
                passed = True

            if render:
                tube.draw(screen, shake_offset=self._shake_offset)

            for player in self.players:
                if player.active:
                    if passed:
                        player.reward += 5
                        player.scores += 0.5
                    self.handle_tube_collision(player, tube, objects)

            if passed and render and objects == "object2":
                lead = next((p for p in self.players if p.active), None)
                if lead is not None:
                    self.shockwaves.spawn(
                        lead.rect.centerx,
                        lead.rect.centery,
                        max_radius=36.0,
                        speed=160.0,
                        color=(250, 204, 21),
                        width=2,
                    )

    def handle_tube_collision(self, player, tube, objects):
        current_object, next_object1, next_object2 = self.collision_handler.get_next_object(player, self.tubes)
        self.collision_handler.update_objects(objects, current_object, next_object1, next_object2)
        if self.collision_handler.check_collision(player, tube):
            self.collision_handler.handle_collision(player)

    def backgrounds(self):
        ox, oy = self._shake_offset
        for bg_x in (0, 360, 720, 1080):
            self.screen.blit(self.image_background, (bg_x + ox, oy))
        dt = max(1e-3, min(0.05, getattr(self, "time_delta", 1.0 / 60.0)))
        self.starfield.update_and_draw(self.screen, dt, drift_x=-1.4, drift_y=0.1, offset=self._shake_offset)
        self.draw_live_network_background()

    def draw(self):
        dt = max(1e-3, min(0.05, getattr(self, "time_delta", 1.0 / 60.0)))
        self.tube_animator.update(dt)
        self.tube_invert_animator.update(dt)
        self.particles.update(dt)
        self.shockwaves.update(dt)
        self._shake_offset = self.screen_shake.update(dt)
        self.backgrounds()
        self.draw_interfaces()

    def draw_players(self, player, draw_hud: bool = True):
        dt = max(1e-3, min(0.05, getattr(self, "time_delta", 1.0 / 60.0)))
        player.update_visuals(dt)
        ox, oy = self._shake_offset
        player.trail.draw(self.screen, offset=(ox, oy))

        frame = player.animator.get_frame() if player.animator is not None else self.flappy_ghost
        if frame is None:
            frame = self.flappy_ghost
        tilt = max(-25.0, min(22.0, -player.dy * 3.0))
        if abs(tilt) > 1.0:
            frame = pygame.transform.rotate(frame, tilt)

        fx = player.rect.centerx - frame.get_width() // 2 + ox
        fy = player.rect.centery - frame.get_height() // 2 + oy
        self.screen.blit(frame, (fx, fy))

        if self.mode_game.get("Training AI") and len(self.players) > 1:
            leader_idx, leader_p, _, _, _, _ = self._resolve_leader_and_swarm()
            if player is leader_p:
                cx, cy = int(player.rect.centerx + ox), int(player.rect.centery + oy)
                halo = pygame.Surface((76, 76), pygame.SRCALPHA)
                pygame.draw.circle(halo, (56, 189, 248, 55), (38, 38), 34)
                pygame.draw.circle(halo, (255, 199, 51, 210), (38, 38), 34, 2)
                self.screen.blit(halo, (cx - 38, cy - 38))
                self.draw_styled_label(
                    self.font5_5,
                    f"#{leader_idx + 1}",
                    (cx - 12, cy - 54),
                    color=self.GOLDEN,
                    glow_color=(56, 189, 248),
                )

        if draw_hud:
            self.show_score(player)

    def handle_keys(self):
        for event in pygame.event.get():
            self.event_quit(event)
            self.events(event)
            self.event_keydown(event)
            self.handle_interface_event(event)
        self.pressed_keys = pygame.key.get_pressed()
        self.pressed_mouse = pygame.mouse.get_pressed()
        self.mouse_pos = pygame.mouse.get_pos()

    def event_quit(self, event):
        if event.type == pygame.QUIT:
            self.close_game()

    def close_game(self):
        self.sound_exit.play(loops=0)
        self.game_over, self.exit, self.running = True, True, False

    def event_keydown(self, event):
        if event.type == pygame.KEYDOWN:
            if self.main == 3 and event.key == K_p:
                self.main = -1
            elif self.main == -1 and event.key == K_p:
                self.main = 3
            if self.mode_game["Player"] and self.main == -1 and event.key == self.config.config_keys["key_jump"]:
                if self.players[0].jump(self.physics.jump_force, self.sound_jump):
                    self.spawn_flap_fx(self.players[0])
            if self.main == -1 and self.mode_game["Training AI"]:
                if event.key == pygame.K_ESCAPE:
                    self.restart()
            if self.main == 1 and event.key == K_r:
                self.change_mains({"main": -1, "command": self.reset})

    def events(self, event):
        if event.type == self.EVENT_BACKGROUND and self.main == -1:
            self.speed_tubes += 0.5
            self.config.config_visuals["value_background"] = random.randint(0, 1)
            self.load_images()

    def restart(self):
        if all(not player.active for player in self.players) and self.mode_game["Training AI"]:
            self.reset(False, 1)
        if self.mode_game["Player"] or self.mode_game["AI"]:
            self.change_mains({"main": 1, "color": self.RED, "limit": 100, "command": self.reset})

    def reset(self, running=True, type_reset=0):
        self.running = running
        self.objects()
        self.speed_tubes = 5
        self.particles.clear()
        self.shockwaves.clear()
        self.instances()
        if type_reset == 0 and self.players:
            self.players[0].reset()

    def type_mode(self):
        self.ai_handler.actions_AI(self.models if self.mode_game["Training AI"] else self.model_training)

    def get_reward(self, reward: list) -> list:
        return self.ai_handler.get_reward(reward)

    def item_repeat_run(self):
        self.handle_keys()
        pygame.display.flip()
        self.time_delta = self.clock.tick(self.FPS) / 1000.0

    def run(self):
        self.running = True
        while self.running:
            self.item_repeat_run()
            self.draw()

    def main_run(self):
        if self.mode_game["AI"] or self.mode_game["Training AI"]:
            self.type_mode()
        hud_drawn = False
        for player in self.players:
            if player.active:
                self.update(player)
                self.draw_players(player, draw_hud=not hud_drawn)
                hud_drawn = True
        self.creates_tubes(render=True)
        self.particles.draw(self.screen, offset=self._shake_offset)
        self.shockwaves.draw(self.screen, offset=self._shake_offset)
        self.draw_generation()

    def run_with_models(self):
        self.running = True
        while self.running and not self.game_over:
            self.draw()
            if self.main == -1:
                self.main_run()
            self.item_repeat_run()
        return self.get_reward([])
