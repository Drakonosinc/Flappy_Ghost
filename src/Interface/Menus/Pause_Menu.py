from .Base_Menu import BaseMenu
class Pause(BaseMenu):
    def __init__(self, interface):
        super().__init__(interface)
        self.buttons = {}
    def setup_buttons(self):
        factory = self.interface.button_factory_f2_5
        self.buttons['reset'] = factory.create_TextButton({"text": "Reset","position": (35,self.HEIGHT/2-150),"command1":self.interface.reset,"command2":lambda:self.change_mains({"main":-1})})
        self.buttons['option'] = factory.create_TextButton({"text": "Option","position": (35,self.HEIGHT/2-100),"command1":lambda:self.change_mains({"main":4})})
        self.buttons['menu'] = factory.create_TextButton({"text": "Menu","position": (35,self.HEIGHT/2-50),"command1":self.interface.reset,"command2":lambda:self.change_mains({"main":0,"run":True}),"command3":self.interface.check_sounds})
        self.buttons['exit'] = factory.create_TextButton({"text": "Exit","position": (35,self.HEIGHT/2),"sound_touch": self.interface.sound_exit,"command1":self.interface.close_game})
        self._setup_ui_manager(*self.buttons.values())
    def render(self):
        self.filt(self.WIDTH, self.HEIGHT, 165, (6, 10, 22))
        self.draw_hud_frame(
            (22, int(self.HEIGHT / 2 - 165), 215, 215),
            accent_color=(56, 189, 248),
            bg_alpha=165,
            corner_size=12,
        )
        self.draw_menu_title(self.interface.font3, "Pause", (35, int(self.HEIGHT / 2 - 250)))
        self.draw_ui()
        self.draw_post_overlay()