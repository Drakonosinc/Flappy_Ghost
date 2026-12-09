from pygame import Rect
from pyforgefx import TrailRenderer


class Player:
    def __init__(self, x, y, width, height, animator=None):
        self.rect = Rect(x, y, width, height)
        self.reset_position = (x, y, width, height)
        self.dy: float = 0
        self.isjumper: bool = False
        self.reward: float = 0
        self.scores: float = 0
        self.active: bool = True
        self.hit_timer: float = 0.0
        self.animator = animator
        self.trail = TrailRenderer(max_points=12, color=(135, 206, 250), tail_color=(129, 140, 248), start_radius=8.0)

    def jump(self, jumper_value, sound):
        self.isjumper = True
        if self.isjumper:
            self.dy = jumper_value
            if sound is not None:
                sound.play()
            self.isjumper = False
            if self.animator is not None:
                self.animator.play("flap", force_restart=True)
            return True
        return False

    def trigger_hit(self):
        self.hit_timer = 0.35
        if self.animator is not None:
            self.animator.play("hit", force_restart=True)

    def reset(self):
        self.rect = Rect(*self.reset_position)
        self.dy = 0
        self.isjumper = False
        self.scores = 0
        self.active = True
        self.hit_timer = 0.0
        if self.animator is not None:
            self.animator.play("idle", force_restart=True)
        self.trail.clear()

    def update_visuals(self, dt: float = 1.0 / 60.0):
        if self.hit_timer > 0.0:
            self.hit_timer = max(0.0, self.hit_timer - dt)
            if self.animator is not None and self.animator.current_state != "hit":
                self.animator.play("hit")
        else:
            target = "flap" if self.dy < -0.5 else "idle"
            if self.animator is not None:
                self.animator.play(target)

        if self.animator is not None:
            self.animator.update(dt)

        self.trail.update(dt)
        self.trail.push(self.rect.centerx, self.rect.centery)

    def check_collision(self, other_rect):
        target = other_rect.rect if hasattr(other_rect, "rect") else other_rect
        return self.rect.colliderect(target)
