import math
import pygame
import threading
import time


class Vector2D:
    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y
    
    def __add__(self, other):
        return Vector2D(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vector2D(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vector2D(self.x * scalar, self.y * scalar)
    
    def __truediv__(self, scalar):
        if scalar != 0:
            return Vector2D(self.x / scalar, self.y / scalar)
        return Vector2D(0, 0)
    
    def magnitude(self):
        return math.sqrt(self.x * self.x + self.y * self.y)
    
    def normalize(self):
        mag = self.magnitude()
        if mag > 0:
            return self / mag
        return Vector2D(0, 0)
    
    def dot(self, other):
        return self.x * other.x + self.y * other.y


class PhysicsEngine:
    @staticmethod
    def check_collision(ball, pin):
        dx = ball.position.x - pin.position.x
        dy = ball.position.y - pin.position.y
        distance = math.sqrt(dx * dx + dy * dy)
        return distance < (ball.radius + pin.radius)
    
    @staticmethod
    def calculate_pin_fall(ball, pin, angle_threshold=0.3):
        relative_velocity = ball.velocity
        speed = relative_velocity.magnitude()
        
        if speed < 2:
            return False
        
        dx = pin.position.x - ball.position.x
        dy = pin.position.y - ball.position.y
        impact_vector = Vector2D(dx, dy).normalize()
        velocity_normalized = ball.velocity.normalize()
        
        dot_product = impact_vector.dot(velocity_normalized)
        
        if dot_product > angle_threshold:
            return True
        elif speed > 10 and dot_product > -0.2:
            return True
        return False
    
    @staticmethod
    def calculate_chain_reaction(pins, fallen_indices):
        new_fallen = set(fallen_indices.copy())
        changed = True
        
        while changed:
            changed = False
            for i, pin in enumerate(pins):
                if i in new_fallen:
                    continue
                for j in new_fallen:
                    if i == j:
                        continue
                    dx = pin.position.x - pins[j].position.x
                    dy = pin.position.y - pins[j].position.y
                    distance = math.sqrt(dx * dx + dy * dy)
                    if distance < pin.radius * 2.5:
                        new_fallen.add(i)
                        changed = True
                        break
        
        return new_fallen


class SoundManager:
    def __init__(self):
        self.sound_enabled = True
        self._sounds = {}
        self._lock = threading.Lock()
        self._initialized = False
    
    def initialize(self):
        if self._initialized:
            return
        try:
            pygame.mixer.init()
            self._initialized = True
            self._create_sounds()
        except Exception as e:
            print(f"音效初始化失败: {e}")
            self.sound_enabled = False
    
    def _create_sounds(self):
        sample_rate = 44100
        try:
            strike_sound = self._generate_strike_sound(sample_rate)
            if strike_sound:
                self._sounds['strike'] = strike_sound
            
            hit_sound = self._generate_hit_sound(sample_rate)
            if hit_sound:
                self._sounds['hit'] = hit_sound
            
            roll_sound = self._generate_roll_sound(sample_rate)
            if roll_sound:
                self._sounds['roll'] = roll_sound
        except Exception as e:
            print(f"创建音效失败: {e}")
    
    def _generate_strike_sound(self, sample_rate):
        try:
            import array
            import math
            
            duration = 0.5
            freq = 150
            num_samples = int(duration * sample_rate)
            buf = array.array('h', [0]) * num_samples
            
            for i in range(num_samples):
                t = float(i) / sample_rate
                decay = math.exp(-t * 3)
                value = int(32767 * 0.5 * decay * math.sin(2 * math.pi * freq * t))
                buf[i] = value
            
            sound = pygame.mixer.Sound(buffer=buf)
            return sound
        except Exception:
            return None
    
    def _generate_hit_sound(self, sample_rate):
        try:
            import array
            import math
            
            duration = 0.3
            freq = 300
            num_samples = int(duration * sample_rate)
            buf = array.array('h', [0]) * num_samples
            
            for i in range(num_samples):
                t = float(i) / sample_rate
                decay = math.exp(-t * 5)
                value = int(32767 * 0.4 * decay * math.sin(2 * math.pi * freq * t))
                buf[i] = value
            
            sound = pygame.mixer.Sound(buffer=buf)
            return sound
        except Exception:
            return None
    
    def _generate_roll_sound(self, sample_rate):
        try:
            import array
            import random
            import math
            
            duration = 0.2
            num_samples = int(duration * sample_rate)
            buf = array.array('h', [0]) * num_samples
            
            for i in range(num_samples):
                t = float(i) / sample_rate
                decay = math.exp(-t * 2)
                noise = random.uniform(-1, 1)
                value = int(32767 * 0.1 * decay * noise)
                buf[i] = value
            
            sound = pygame.mixer.Sound(buffer=buf)
            return sound
        except Exception:
            return None
    
    def play_sound(self, sound_name):
        if not self.sound_enabled or not self._initialized:
            return
        
        def play():
            with self._lock:
                if sound_name in self._sounds:
                    try:
                        self._sounds[sound_name].play()
                    except Exception:
                        pass
        
        thread = threading.Thread(target=play, daemon=True)
        thread.start()
    
    def play_strike(self):
        self.play_sound('strike')
    
    def play_hit(self):
        self.play_sound('hit')
    
    def play_roll(self):
        self.play_sound('roll')


class AnimationManager:
    def __init__(self):
        self.animations = []
        self._lock = threading.Lock()
    
    def add_pin_fall_animation(self, pin, callback=None):
        animation = {
            'type': 'pin_fall',
            'pin': pin,
            'start_time': time.time(),
            'duration': 0.5,
            'callback': callback
        }
        with self._lock:
            self.animations.append(animation)
    
    def update(self):
        current_time = time.time()
        with self._lock:
            to_remove = []
            for i, animation in enumerate(self.animations):
                elapsed = current_time - animation['start_time']
                if elapsed >= animation['duration']:
                    if animation['callback']:
                        animation['callback']()
                    to_remove.append(i)
            
            for i in reversed(to_remove):
                self.animations.pop(i)
    
    def get_pin_rotation(self, pin):
        with self._lock:
            for animation in self.animations:
                if animation['type'] == 'pin_fall' and animation['pin'] is pin:
                    elapsed = time.time() - animation['start_time']
                    progress = min(elapsed / animation['duration'], 1.0)
                    return progress * 90
        return 0
