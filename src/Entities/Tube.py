import os
import pygame


class Tube:
    _surface_cache: dict[tuple[str, int, int, int], pygame.Surface] = {}

    def __init__(self, x, y, angle, width, height, objects):
        self.rect = pygame.Rect(x, y, width, height)
        self.reset_position = (x, y, width, height)
        self.angle = angle
        self.objects = objects
        self.config_visuals = objects.config.config_visuals
        self.load_tube_image(angle, width, height)

    def load_tube_image(self, angle, width_image, height_image):
        tube_file = self.config_visuals["tubes"][self.config_visuals["value_tubes"]]
        full_path = os.path.join(self.objects.image_path, tube_file)
        key = (full_path, int(angle), int(width_image), int(height_image))
        if key not in Tube._surface_cache:
            raw = pygame.image.load(full_path)
            if pygame.display.get_surface():
                raw = raw.convert_alpha()
            rotated = pygame.transform.rotate(raw, angle) if angle else raw
            Tube._surface_cache[key] = pygame.transform.smoothscale(rotated, (width_image, height_image))
        self.tube_image = Tube._surface_cache[key]

    def draw(self, screen, shake_offset: tuple[int, int] = (0, 0)):
        ox, oy = shake_offset
        anim = getattr(self.objects, "tube_invert_animator" if self.angle == 180 else "tube_animator", None)
        frame = anim.get_frame() if anim is not None else self.tube_image
        if frame is None:
            frame = self.tube_image
        fx = self.rect.centerx - frame.get_width() // 2 + ox
        fy = self.rect.centery - frame.get_height() // 2 + oy
        screen.blit(frame, (fx, fy))

    def move_tube_x(self, speed):
        self.rect.x -= speed

    def move_tube_y(self, speed):
        self.rect.y -= speed

    def reset(self):
        self.rect = pygame.Rect(*self.reset_position)
