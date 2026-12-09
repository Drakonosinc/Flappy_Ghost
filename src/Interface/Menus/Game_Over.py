from .Base_Menu import BaseMenu
class GameOver(BaseMenu):
    def __init__(self, interface):
        super().__init__(interface)
        self.buttons = {}
    def setup_buttons(self):
        factory = self.interface.button_factory_f2_5
        self.buttons['reset'] = factory.create_TextButton({"text": "Press R to Restart","position": (120,self.HEIGHT/2-150),"command1":self.interface.reset,"command2":lambda:self.change_mains({"main":-1})})
        self.buttons['quit'] = factory.create_TextButton({"text": "Exit The Game","position": (120,self.HEIGHT/2-100),"sound_touch": self.interface.sound_exit,"command1":self.interface.close_game})
        self.buttons['main'] = factory.create_TextButton({"text": "Exit The Menu","position": (120,self.HEIGHT/2-50),"command1":self.interface.reset,"command2":lambda:self.change_mains({"main":0,"run":True,"command":self.interface.check_sounds})})
        self._setup_ui_manager(*self.buttons.values())
    def render(self):
        self.filt(self.WIDTH, self.HEIGHT, 175, (28, 6, 14))
        self.draw_hud_frame(
            (104, int(self.HEIGHT / 2 - 165), 375, 165),
            accent_color=(239, 68, 68),
            bg_alpha=170,
            corner_size=12,
        )
        self.draw_menu_title(
            self.interface.font4,
            "Game Over",
            (120, int(self.HEIGHT / 2 - 250)),
            main_color=(255, 95, 95),
            glow_color=(239, 68, 68),
        )
        self.draw_ui()
        self.draw_post_overlay()