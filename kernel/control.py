import pygame
import math
from .engine import Vector2D, PhysicsEngine


class InputState:
    def __init__(self):
        self.mouse_pos = (0, 0)
        self.mouse_pressed = (False, False, False)
        self.mouse_down = False
        self.mouse_just_pressed = False
        self.mouse_just_released = False
        self._first_update = True
    
    def update(self):
        self.mouse_pos = pygame.mouse.get_pos()
        new_mouse_pressed = pygame.mouse.get_pressed()
        
        self.mouse_just_pressed = False
        self.mouse_just_released = False
        
        if self._first_update:
            self._first_update = False
            self.mouse_down = new_mouse_pressed[0]
            self.mouse_pressed = new_mouse_pressed
            return
        
        if not self.mouse_down and new_mouse_pressed[0]:
            self.mouse_just_pressed = True
        
        if self.mouse_down and not new_mouse_pressed[0]:
            self.mouse_just_released = True
        
        self.mouse_pressed = new_mouse_pressed
        self.mouse_down = new_mouse_pressed[0]
    
    def reset(self):
        self._first_update = True
        self.mouse_just_pressed = False
        self.mouse_just_released = False


class GameController:
    def __init__(self, game_engine, power_bar, aim_line, sound_manager):
        self.game_engine = game_engine
        self.power_bar = power_bar
        self.aim_line = aim_line
        self.sound_manager = sound_manager
        self.input_state = InputState()
        
        self.state = 'idle'
        self.charging_start_pos = None
        self.release_power = 0
        self.release_angle = 0
    
    def handle_events(self, events):
        pass
    
    def update(self):
        self.input_state.update()
        
        if self.state == 'idle':
            if self.input_state.mouse_just_pressed:
                self._start_charging()
        
        elif self.state == 'charging':
            self.power_bar.update()
            self._update_aim()
            
            if self.input_state.mouse_just_released:
                self._release_ball()
        
        elif self.state == 'rolling':
            self.game_engine.update()
            
            if self.game_engine.ball_is_gone():
                self.state = 'idle'
                return 'round_complete'
        
        return None
    
    def _start_charging(self):
        self.state = 'charging'
        self.charging_start_pos = self.input_state.mouse_pos
        self.power_bar.start_charging()
        self.aim_line.visible = True
        
        ball = self.game_engine.get_ball()
        self.aim_line.start_x = int(ball.position.x)
        self.aim_line.start_y = int(ball.position.y)
        self.aim_line.angle = 0
    
    def _update_aim(self):
        mouse_x, mouse_y = self.input_state.mouse_pos
        self.aim_line.set_angle(mouse_x, mouse_y)
    
    def _release_ball(self):
        self.state = 'rolling'
        self.release_power = self.power_bar.stop_charging()
        self.release_angle = self.aim_line.angle
        self.aim_line.visible = False
        
        speed = self.release_power * 0.25 + 8
        
        velocity = Vector2D(
            math.cos(self.release_angle) * speed,
            math.sin(self.release_angle) * speed
        )
        
        if velocity.y > 1:
            velocity.y = 1
        
        if velocity.y >= 0:
            velocity.y = -3
        
        self.game_engine.launch_ball(velocity)
        self.sound_manager.play_roll()
    
    def reset_for_new_round(self):
        self.state = 'idle'
        self.power_bar.active = False
        self.aim_line.visible = False
        self.input_state.reset()
    
    def get_state(self):
        return self.state


class GameEngine:
    def __init__(self, screen_width, screen_height, animation_manager, sound_manager):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.animation_manager = animation_manager
        self.sound_manager = sound_manager
        
        self.lane_center_x = screen_width // 2
        
        self.lane_bottom_y = screen_height * 0.85
        self.lane_top_y = screen_height * 0.12
        
        self.lane_bottom_width = screen_width * 0.65
        self.lane_top_width = screen_width * 0.12
        
        self.gutter_width = 40
        
        self.ball = None
        self.pins = []
        self.fallen_pins = set()
        self.pending_fallen = set()
        self.ball_launched = False
        
        self._init_ball()
        self._init_pins()
    
    def get_scale_at_y(self, y):
        total_height = self.lane_bottom_y - self.lane_top_y
        if total_height <= 0:
            return 1.0
        
        ratio = (y - self.lane_top_y) / total_height
        ratio = max(0.0, min(1.0, ratio))
        
        min_scale = self.lane_top_width / self.lane_bottom_width
        scale = min_scale + (1.0 - min_scale) * ratio
        
        return scale
    
    def get_lane_bounds_at_y(self, y):
        scale = self.get_scale_at_y(y)
        current_width = self.lane_bottom_width * scale
        left = self.lane_center_x - current_width / 2
        right = self.lane_center_x + current_width / 2
        return left, right
    
    def is_in_gutter(self, x, y):
        if y < self.lane_top_y or y > self.lane_bottom_y:
            return False
        
        left, right = self.get_lane_bounds_at_y(y)
        return x < left or x > right
    
    def _init_ball(self):
        ball_x = self.lane_center_x
        ball_y = self.lane_bottom_y - 60
        self.ball = BowlingBall(ball_x, ball_y)
    
    def _init_pins(self):
        self.pins = []
        self.fallen_pins = set()
        self.pending_fallen = set()
        
        pin_rows = [1, 2, 3, 4]
        
        top_scale = self.get_scale_at_y(self.lane_top_y)
        
        lane_top_width = self.lane_bottom_width * top_scale
        
        pin_spacing_base = lane_top_width / 5
        
        row_spacing = 35
        
        start_y = self.lane_top_y + 60
        
        for row_idx, pin_count in enumerate(pin_rows):
            row_y = start_y + row_idx * row_spacing
            row_scale = self.get_scale_at_y(row_y)
            pin_spacing = pin_spacing_base * row_scale
            
            total_width = (pin_count - 1) * pin_spacing
            start_x = self.lane_center_x - total_width / 2
            
            for pin_idx in range(pin_count):
                pin_x = start_x + pin_idx * pin_spacing
                pin = BowlingPin(pin_x, row_y)
                pin.base_radius = 12
                pin.base_height = 35
                pin.radius = int(pin.base_radius * row_scale)
                pin.height = int(pin.base_height * row_scale)
                self.pins.append(pin)
    
    def get_ball(self):
        return self.ball
    
    def get_pins(self):
        return self.pins
    
    def get_fallen_pins_count(self):
        return len(self.fallen_pins)
    
    def get_remaining_pins(self):
        remaining = []
        for i, pin in enumerate(self.pins):
            if i not in self.fallen_pins:
                remaining.append(pin)
        return remaining
    
    def all_pins_fallen(self):
        return len(self.fallen_pins) >= len(self.pins)
    
    def launch_ball(self, velocity):
        if self.ball:
            self.ball.velocity = velocity
            self.ball_launched = True
    
    def ball_is_gone(self):
        if not self.ball_launched:
            return False
        
        ball = self.ball
        
        if ball.position.y < self.lane_top_y - 150:
            return True
        
        if ball.position.x < 0 or ball.position.x > self.screen_width:
            return True
        
        return False
    
    def update(self):
        if not self.ball_launched:
            return
        
        self.ball.update()
        
        ball_scale = self.get_scale_at_y(self.ball.position.y)
        self.ball.radius = int(self.ball.base_radius * ball_scale)
        
        for pin in self.pins:
            pin_scale = self.get_scale_at_y(pin.position.y)
            pin.radius = int(pin.base_radius * pin_scale)
        
        in_gutter = self.is_in_gutter(self.ball.position.x, self.ball.position.y)
        
        if not in_gutter:
            for i, pin in enumerate(self.pins):
                if i in self.fallen_pins or i in self.pending_fallen:
                    continue
                
                if PhysicsEngine.check_collision(self.ball, pin):
                    if PhysicsEngine.calculate_pin_fall(self.ball, pin):
                        self.pending_fallen.add(i)
                        
                        def create_callback(idx):
                            return lambda: self._on_pin_animation_complete(idx)
                        
                        self.animation_manager.add_pin_fall_animation(pin, create_callback(i))
                        self.sound_manager.play_hit()
        
        if len(self.pending_fallen) > 0:
            chain_reaction = PhysicsEngine.calculate_chain_reaction(
                self.pins, list(self.pending_fallen)
            )
            for idx in chain_reaction:
                if idx not in self.pending_fallen and idx not in self.fallen_pins:
                    self.pending_fallen.add(idx)
                    
                    def create_callback(idx):
                        return lambda: self._on_pin_animation_complete(idx)
                    
                    self.animation_manager.add_pin_fall_animation(self.pins[idx], create_callback(idx))
    
    def _on_pin_animation_complete(self, pin_index):
        self.fallen_pins.add(pin_index)
        if pin_index in self.pending_fallen:
            self.pending_fallen.remove(pin_index)
    
    def reset_ball(self):
        self._init_ball()
        self.ball_launched = False
    
    def reset_for_new_round(self):
        self.reset_ball()
        remaining_pins = []
        for i, pin in enumerate(self.pins):
            if i not in self.fallen_pins:
                remaining_pins.append(pin)
        
        self.pins = remaining_pins
        temp_fallen = self.fallen_pins.copy()
        self.fallen_pins = set()
        self.pending_fallen = set()
        return len(temp_fallen)
    
    def reset_all(self):
        self._init_ball()
        self._init_pins()
        self.ball_launched = False
    
    def draw(self, screen):
        self._draw_lane_perspective(screen)
        
        for i, pin in enumerate(self.pins):
            if i in self.fallen_pins:
                continue
            
            rotation = self.animation_manager.get_pin_rotation(pin)
            scale = self.get_scale_at_y(pin.position.y)
            pin.draw(screen, rotation, scale)
        
        if self.ball:
            ball_y = self.ball.position.y
            if ball_y < self.lane_top_y - 50:
                pass
            else:
                scale = self.get_scale_at_y(ball_y)
                in_gutter = self.is_in_gutter(self.ball.position.x, ball_y)
                
                if not in_gutter:
                    self.ball.draw(screen, scale)
    
    def _draw_lane_perspective(self, screen):
        lane_points = []
        
        bl = self.lane_center_x - self.lane_bottom_width / 2
        br = self.lane_center_x + self.lane_bottom_width / 2
        tl = self.lane_center_x - self.lane_top_width / 2
        tr = self.lane_center_x + self.lane_top_width / 2
        
        lane_points = [
            (int(tl), int(self.lane_top_y)),
            (int(tr), int(self.lane_top_y)),
            (int(br), int(self.lane_bottom_y)),
            (int(bl), int(self.lane_bottom_y)),
        ]
        
        pygame.draw.polygon(screen, (210, 180, 140), lane_points)
        
        num_arrows = 7
        for i in range(num_arrows + 1):
            ratio = i / num_arrows
            y = self.lane_top_y + ratio * (self.lane_bottom_y - self.lane_top_y)
            left, right = self.get_lane_bounds_at_y(y)
            
            pygame.draw.line(screen, (180, 150, 110), 
                           (int(left), int(y)), (int(right), int(y)), 2)
        
        gutter_bl = bl - self.gutter_width
        gutter_br = br
        gutter_tl = tl - self.gutter_width * 0.3
        gutter_tr = tl
        
        left_gutter = [
            (int(gutter_tl), int(self.lane_top_y)),
            (int(gutter_tr), int(self.lane_top_y)),
            (int(gutter_br), int(self.lane_bottom_y)),
            (int(gutter_bl), int(self.lane_bottom_y)),
        ]
        pygame.draw.polygon(screen, (60, 45, 30), left_gutter)
        
        gutter_bl2 = br
        gutter_br2 = br + self.gutter_width
        gutter_tl2 = tr
        gutter_tr2 = tr + self.gutter_width * 0.3
        
        right_gutter = [
            (int(gutter_tl2), int(self.lane_top_y)),
            (int(gutter_tr2), int(self.lane_top_y)),
            (int(gutter_br2), int(self.lane_bottom_y)),
            (int(gutter_bl2), int(self.lane_bottom_y)),
        ]
        pygame.draw.polygon(screen, (60, 45, 30), right_gutter)
        
        pygame.draw.polygon(screen, (100, 80, 60), lane_points, 3)
        
        pin_area_y = self.lane_top_y + 50
        left, right = self.get_lane_bounds_at_y(pin_area_y)
        pygame.draw.line(screen, (139, 69, 19), 
                        (int(left), int(pin_area_y - 10)), 
                        (int(right), int(pin_area_y - 10)), 3)


class BowlingBall:
    def __init__(self, x, y):
        self.position = Vector2D(x, y)
        self.velocity = Vector2D(0, 0)
        self.base_radius = 22
        self.color = (30, 30, 80)
        self.friction = 0.9995
        self.radius = self.base_radius
    
    def update(self):
        self.position = self.position + self.velocity
        
        self.velocity.x *= self.friction
        if self.velocity.y < 0:
            pass
        else:
            self.velocity.y *= 0.95
    
    def draw(self, screen, scale=1.0):
        radius = int(self.base_radius * scale)
        x = int(self.position.x)
        y = int(self.position.y)
        
        pygame.draw.circle(screen, (10, 10, 30), (x, y), radius + 2)
        
        pygame.draw.circle(screen, self.color, (x, y), radius)
        
        if scale > 0.5:
            hole_offset = int(5 * scale)
            hole_size = max(1, int(3 * scale))
            pygame.draw.circle(screen, (60, 60, 100), 
                              (x - hole_offset, y - hole_offset), hole_size)
            pygame.draw.circle(screen, (60, 60, 100), 
                              (x + hole_offset, y - int(hole_offset * 0.6)), max(1, hole_size - 1))
            pygame.draw.circle(screen, (60, 60, 100), 
                              (x, y + hole_offset), max(1, hole_size - 1))
        
        self.radius = radius


class BowlingPin:
    def __init__(self, x, y):
        self.position = Vector2D(x, y)
        self.base_radius = 8
        self.radius = 8
        self.color = (255, 255, 255)
        self.base_height = 25
        self.height = 25
    
    def draw(self, screen, rotation=0, scale=1.0):
        x = int(self.position.x)
        y = int(self.position.y)
        
        radius = int(self.base_radius * scale)
        height = int(self.base_height * scale)
        
        if rotation > 0:
            offset = int(rotation / 3 * scale)
            pygame.draw.ellipse(screen, (200, 200, 200), 
                              (x - radius, y - height + offset, 
                               radius * 2, height))
            if scale > 0.5:
                stripe_y = int(8 * scale)
                stripe_h = int(6 * scale)
                pygame.draw.ellipse(screen, (150, 50, 50), 
                                  (x - radius + 2, y - height + offset + stripe_y, 
                                   radius * 2 - 4, stripe_h))
        else:
            pygame.draw.ellipse(screen, self.color, 
                              (x - radius, y - height, 
                               radius * 2, height))
            if scale > 0.5:
                stripe_y = int(8 * scale)
                stripe_h = int(6 * scale)
                pygame.draw.ellipse(screen, (200, 50, 50), 
                                  (x - radius + 2, y - height + stripe_y, 
                                   radius * 2 - 4, stripe_h))
                bottom_y = int(-5 * scale)
                bottom_h = int(4 * scale)
                pygame.draw.ellipse(screen, (200, 50, 50), 
                                  (x - radius + 2, y + bottom_y, 
                                   radius * 2 - 4, bottom_h))
        
        head_radius = max(1, radius - 1)
        pygame.draw.circle(screen, (220, 220, 220), (x, y - height), head_radius)
        
        self.radius = radius
        self.height = height
