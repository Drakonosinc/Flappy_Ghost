import pygame
from .Base_Menu import BaseMenu
from pygame.locals import KEYDOWN
class KeysMenu(BaseMenu):
    def __init__(self, interface):
        super().__init__(interface)
        self.utils_keys={"key_jump":False}
        self.buttons = {}
        self.buttons_keys = {}
        self.key = None
        self.key_name = None
        self.button_key = None
    def setup_buttons(self):
        factory = self.interface.button_factory_f2_5
        self.buttons['back'] = factory.create_TextButton({"font": self.interface.font1,"text": "←","position": (35,self.HEIGHT-100),"command1":lambda:self.change_mains({"main":4})})
        self.buttons_keys['space_button'] = factory.create_TextButton({"text": self.config.config_keys["Name_key1"],"position": (35,self.HEIGHT/2-150),"command1":lambda:self.change_keys("key_jump","Name_key1",self.buttons_keys["space_button"])})
        self.buttons['save'] = factory.create_TextButton({"text": "Save config","position": (self.WIDTH/2+80,self.HEIGHT-85),"command1":self.config.save_config})
        self.buttons['default'] = factory.create_TextButton({"text": "Default config","position": (self.WIDTH/2+50,self.HEIGHT-50),"command1":lambda:(self.config.config(keys=True),self.change_mains({"main":6,"command":self.setup_buttons}))})
        self._setup_ui_manager(*self.buttons.values(), *self.buttons_keys.values())
    def change_keys(self,key,key_name,button=None):
        self.key=key
        self.key_name=key_name
        self.button_key=button
        for k in self.utils_keys.keys():self.utils_keys[k]=False if k!=self.key else not self.utils_keys[self.key]
        self.check_item(self.utils_keys,self.interface.SKYBLUE,self.interface.WHITE,"color",**{"key_jump":self.buttons_keys["space_button"]})
    def event_keys(self,event):
        if self.key is not None and (self.utils_keys[self.key] and event.type == KEYDOWN):
            self.config.config_keys[self.key] = event.key
            key_label = (
                "SPACE"
                if event.key == 32
                else (event.unicode.upper() if event.unicode and event.unicode.strip() else pygame.key.name(event.key).upper())
            )
            self.config.config_keys[self.key_name] = key_label
            if self.button_key is not None:
                self.check_item(self.config.config_keys, key_label, self.interface.WHITE, "text", **{self.key: self.button_key})
            self.change_keys(self.key, self.key_name)
    def handle_event(self, event) -> bool:
        if event.type == KEYDOWN:
            self.event_keys(event)
        return super().handle_event(event)
    def render(self):
        self.draw_retro_backdrop(show_grid=True, show_particles=True)
        self.draw_hud_frame(
            (22, int(self.HEIGHT / 2 - 165), 230, 75),
            accent_color=(168, 85, 247),
            bg_alpha=150,
            corner_size=12,
        )
        self.draw_hud_frame(
            (int(self.WIDTH / 2 + 34), self.HEIGHT - 96, 305, 86),
            accent_color=(56, 189, 248),
            bg_alpha=150,
            corner_size=10,
        )
        self.draw_menu_title(self.interface.font3, "Keys", (35, int(self.HEIGHT / 2 - 250)))
        self.draw_ui()
        self.draw_post_overlay()