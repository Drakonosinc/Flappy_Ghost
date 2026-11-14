import os
import pygame
from pygame.locals import *
from pyforgeai import *
from pyforgefx import Animator, SpriteFXGenerator, SpriteSheet
from .Config_Loader import *


class load_elements:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Flappy Ghost")
        self.config = Config()
        self.config.load_config()
        self.config_screen()
        self.load_images()
        self.load_fonts()
        self.load_sounds()
        self.define_colors()
        self.new_events()

    def config_screen(self):
        self.width, self.height = 800, 600
        self.screen = pygame.display.set_mode((self.width, self.height))

    def load_AI(self):
        use_tf = bool(self.config.config_AI.get("type_model", {}).get("Tensorflow", False))
        framework = "tensorflow" if use_tf else "pytorch"
        ext = ".npz" if use_tf else ".pth"
        ai_dir = os.path.join(self.config.base_dir, "AI")
        os.makedirs(ai_dir, exist_ok=True)
        self.model_path = os.path.join(ai_dir, f"best_model{ext}")
        fallback_pth = os.path.join(ai_dir, "best_model.pth")
        target = self.model_path if os.path.exists(self.model_path) else fallback_pth
        if os.path.exists(target):
            try:
                self.model_training = load_model(target, 16, 1, framework=framework)
            except Exception:
                self.model_training = None
        else:
            self.model_training = None

    def define_colors(self):
        self.GRAY = (127, 127, 127)
        self.WHITE = (255, 255, 255)
        self.BLACK = (0, 0, 0)
        self.GREEN = (0, 255, 0)
        self.BLUE = (0, 0, 255)
        self.SKYBLUE = (135, 206, 235)
        self.YELLOW = (255, 255, 0)
        self.RED = (255, 0, 0)
        self.GOLDEN = (255, 199, 51)

    def image_direct_path(self, image, value):
        return self.config.config_visuals[image][self.config.config_visuals[value]]

    def build_ghost_animator(self) -> Animator:
        return (
            Animator(default_state="idle")
            .add_clip("idle", self._ghost_idle_sheet.slice_strip(8), fps=10.0, loop=True)
            .add_clip("flap", self._ghost_flap_sheet.slice_strip(8), fps=16.0, loop=True)
            .add_clip("hit", self._ghost_hit_sheet.slice_strip(6), fps=18.0, loop=False)
        )

    def load_images(self):
        self.image_path = os.path.join(self.config.base_dir, "images")
        self.spritesheet_dir = os.path.join(self.image_path, "spritesheets")
        os.makedirs(self.spritesheet_dir, exist_ok=True)

        bg_file = self.image_direct_path("background", "value_background")
        bg_raw = pygame.image.load(os.path.join(self.image_path, bg_file))
        if pygame.display.get_surface():
            bg_raw = bg_raw.convert()
        self.image_background = bg_raw

        flyer_file = self.image_direct_path("flyers", "value_flyers")
        ghost_raw = pygame.image.load(os.path.join(self.image_path, flyer_file))
        if pygame.display.get_surface():
            ghost_raw = ghost_raw.convert_alpha()
        self.flappy_ghost = pygame.transform.smoothscale(ghost_raw, (100, 100))

        flyer_stem = os.path.splitext(os.path.basename(flyer_file))[0]
        idle_path = os.path.join(self.spritesheet_dir, f"{flyer_stem}_idle_strip8.png")
        flap_path = os.path.join(self.spritesheet_dir, f"{flyer_stem}_flap_strip8.png")
        hit_path = os.path.join(self.spritesheet_dir, f"{flyer_stem}_hit_strip6.png")

        if os.path.exists(idle_path) and os.path.exists(flap_path) and os.path.exists(hit_path):
            self._ghost_idle_sheet = SpriteSheet(idle_path)
            self._ghost_flap_sheet = SpriteSheet(flap_path)
            self._ghost_hit_sheet = SpriteSheet(hit_path)
        else:
            self._ghost_idle_sheet = SpriteFXGenerator.generate_bobbing_strip(
                self.flappy_ghost, num_frames=8, amplitude_px=3, glow_color=(140, 190, 255)
            )
            self._ghost_flap_sheet = SpriteFXGenerator.generate_thruster_strip(
                self.flappy_ghost,
                num_frames=8,
                flame_color_core=(220, 245, 255),
                flame_color_outer=(96, 165, 250),
                nozzle_side="bottom",
            )
            self._ghost_hit_sheet = SpriteFXGenerator.generate_shield_hit_strip(
                self.flappy_ghost, num_frames=6, shield_color=(244, 63, 94)
            )
            self._ghost_idle_sheet.save(idle_path)
            self._ghost_flap_sheet.save(flap_path)
            self._ghost_hit_sheet.save(hit_path)

        self.ghost_preview_animator = self.build_ghost_animator()

        tube_file = self.image_direct_path("tubes", "value_tubes")
        tube_stem = os.path.splitext(os.path.basename(tube_file))[0]
        tube_raw = pygame.image.load(os.path.join(self.image_path, tube_file))
        if pygame.display.get_surface():
            tube_raw = tube_raw.convert_alpha()
        tube_base = pygame.transform.smoothscale(tube_raw, (100, self.height // 2))
        tube_inv_base = pygame.transform.smoothscale(pygame.transform.rotate(tube_raw, 180), (100, self.height // 2))

        tube_idle_path = os.path.join(self.spritesheet_dir, f"{tube_stem}_idle_strip8.png")
        tube_inv_path = os.path.join(self.spritesheet_dir, f"{tube_stem}_invert_idle_strip8.png")
        if os.path.exists(tube_idle_path) and os.path.exists(tube_inv_path):
            tube_sheet = SpriteSheet(tube_idle_path)
            tube_inv_sheet = SpriteSheet(tube_inv_path)
        else:
            tube_sheet = SpriteFXGenerator.generate_bobbing_strip(
                tube_base, num_frames=8, amplitude_px=1, glow_color=None
            )
            tube_inv_sheet = SpriteFXGenerator.generate_bobbing_strip(
                tube_inv_base, num_frames=8, amplitude_px=1, glow_color=None
            )
            tube_sheet.save(tube_idle_path)
            tube_inv_sheet.save(tube_inv_path)

        self.tube_animator = Animator(default_state="idle").add_clip(
            "idle", tube_sheet.slice_strip(8), fps=8.0, loop=True
        )
        self.tube_invert_animator = Animator(default_state="idle").add_clip(
            "idle", tube_inv_sheet.slice_strip(8), fps=8.0, loop=True
        )

        if hasattr(self, "players"):
            for p in self.players:
                p.animator = self.build_ghost_animator()

    def load_fonts(self):
        self.font_path = os.path.join(self.config.base_dir, "fonts")
        self.font = pygame.font.Font(None, 25)
        self.font1 = pygame.font.SysFont("times new roman", 80)
        self.font2 = pygame.font.Font(None, 35)
        self.font2_5 = pygame.font.Font(os.path.join(self.font_path, "ka1.ttf"), 30)
        self.font3 = pygame.font.Font(os.path.join(self.font_path, "ka1.ttf"), 60)
        self.font3_5 = pygame.font.Font(os.path.join(self.font_path, "8bitOperatorPlusSC-Bold.ttf"), 30)
        self.font4 = pygame.font.Font(os.path.join(self.font_path, "ka1.ttf"), 75)
        self.font5 = pygame.font.Font(os.path.join(self.font_path, "ka1.ttf"), 20)
        self.font5_5 = pygame.font.Font(os.path.join(self.font_path, "8bitOperatorPlusSC-Bold.ttf"), 20)

    def load_sounds(self):
        self.sound_path = os.path.join(self.config.base_dir, "sounds")
        self.sound_jump = pygame.mixer.Sound(os.path.join(self.sound_path, "jump.aiff"))
        self.sound_touchletters = pygame.mixer.Sound(os.path.join(self.sound_path, "touchletters.wav"))
        self.sound_buttonletters = pygame.mixer.Sound(os.path.join(self.sound_path, "buttonletters.mp3"))
        self.sound_exit = pygame.mixer.Sound(os.path.join(self.sound_path, "exitbutton.wav"))
        self.sound_back = pygame.mixer.Sound(os.path.join(self.sound_path, "sound_back.wav"))
        self.sound_back_game = pygame.mixer.Sound(os.path.join(self.sound_path, "sound_back_game.wav"))
        self.sound_death = pygame.mixer.Sound(os.path.join(self.sound_path, "death.wav"))
        self.sound_back.set_volume(0.4)
        self.sound_back_game.set_volume(0.4)

    def new_events(self):
        self.EVENT_BACKGROUND = pygame.USEREVENT + 2
        pygame.time.set_timer(self.EVENT_BACKGROUND, 10000)
