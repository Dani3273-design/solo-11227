import pygame
import math


class FontManager:
    def __init__(self):
        self.fonts = {}
        self.default_font_size = 36
    
    def get_font(self, size=None):
        if size is None:
            size = self.default_font_size
        
        if size in self.fonts:
            return self.fonts[size]
        
        font_paths = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/msyh.ttf",
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
            None
        ]
        
        for font_path in font_paths:
            try:
                if font_path:
                    font = pygame.font.Font(font_path, size)
                else:
                    font = pygame.font.Font(None, size)
                self.fonts[size] = font
                return font
            except:
                continue
        
        return pygame.font.Font(None, size)
    
    def render_text(self, text, size, color, antialias=True):
        font = self.get_font(size)
        try:
            text_surface = font.render(text, antialias, color)
            return text_surface
        except:
            return font.render(str(text), antialias, color)


class Button:
    def __init__(self, x, y, width, height, text, font_manager, 
                 bg_color=(70, 130, 180), hover_color=(100, 149, 237), 
                 text_color=(255, 255, 255), border_radius=10):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font_manager = font_manager
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_radius = border_radius
        self.is_hovered = False
    
    def update(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)
    
    def draw(self, screen):
        color = self.hover_color if self.is_hovered else self.bg_color
        pygame.draw.rect(screen, color, self.rect, border_radius=self.border_radius)
        pygame.draw.rect(screen, (255, 255, 255), self.rect, 2, border_radius=self.border_radius)
        
        text_surface = self.font_manager.render_text(self.text, 28, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
    
    def is_clicked(self, mouse_pos, mouse_pressed):
        return self.rect.collidepoint(mouse_pos) and mouse_pressed[0]


class PowerBar:
    def __init__(self, x, y, width, height, max_power=100):
        self.rect = pygame.Rect(x, y, width, height)
        self.max_power = max_power
        self.current_power = 0
        self.direction = 1
        self.active = False
    
    def start_charging(self):
        self.active = True
        self.current_power = 0
        self.direction = 1
    
    def stop_charging(self):
        self.active = False
        return self.current_power
    
    def update(self):
        if not self.active:
            return
        
        self.current_power += self.direction * 2
        if self.current_power >= self.max_power:
            self.current_power = self.max_power
            self.direction = -1
        elif self.current_power <= 0:
            self.current_power = 0
            self.direction = 1
    
    def draw(self, screen):
        pygame.draw.rect(screen, (50, 50, 50), self.rect, border_radius=5)
        
        fill_width = int((self.current_power / self.max_power) * (self.rect.width - 4))
        if fill_width > 0:
            power_ratio = self.current_power / self.max_power
            if power_ratio < 0.5:
                color = (0, 255, 0)
            elif power_ratio < 0.8:
                color = (255, 255, 0)
            else:
                color = (255, 0, 0)
            
            fill_rect = pygame.Rect(
                self.rect.x + 2,
                self.rect.y + 2,
                fill_width,
                self.rect.height - 4
            )
            pygame.draw.rect(screen, color, fill_rect, border_radius=3)
        
        pygame.draw.rect(screen, (200, 200, 200), self.rect, 2, border_radius=5)


class AimLine:
    def __init__(self, start_x, start_y, max_length=500):
        self.start_x = start_x
        self.start_y = start_y
        self.max_length = max_length
        self.angle = 0
        self.visible = False
    
    def set_angle(self, mouse_x, mouse_y):
        dx = mouse_x - self.start_x
        dy = mouse_y - self.start_y
        self.angle = math.atan2(dy, dx)
    
    def get_end_point(self):
        end_x = self.start_x + math.cos(self.angle) * self.max_length
        end_y = self.start_y + math.sin(self.angle) * self.max_length
        return (end_x, end_y)
    
    def draw(self, screen):
        if not self.visible:
            return
        
        end_x, end_y = self.get_end_point()
        
        for i in range(0, int(self.max_length), 20):
            x = int(self.start_x + math.cos(self.angle) * i)
            y = int(self.start_y + math.sin(self.angle) * i)
            pygame.draw.circle(screen, (255, 255, 0), (x, y), 3)
        
        pygame.draw.line(screen, (255, 255, 0), 
                         (self.start_x, self.start_y), (end_x, end_y), 2)


class ScorePanel:
    def __init__(self, x, y, font_manager):
        self.x = x
        self.y = y
        self.font_manager = font_manager
        self.scores = []
        self.current_round = 1
    
    def add_score(self, pins_down):
        self.scores.append(pins_down)
    
    def get_total_pins(self):
        return sum(self.scores)
    
    def get_total_rounds(self):
        return len(self.scores)
    
    def draw(self, screen):
        title = self.font_manager.render_text(f"第 {self.current_round} 轮", 24, (255, 255, 255))
        screen.blit(title, (self.x, self.y))
        
        total_text = self.font_manager.render_text(f"已击倒: {self.get_total_pins()} 瓶", 20, (200, 200, 200))
        screen.blit(total_text, (self.x, self.y + 30))
        
        if len(self.scores) > 0:
            last_text = self.font_manager.render_text(f"上一轮: {self.scores[-1]} 瓶", 20, (180, 180, 180))
            screen.blit(last_text, (self.x, self.y + 55))


class ResultScreen:
    def __init__(self, x, y, width, height, font_manager):
        self.rect = pygame.Rect(x, y, width, height)
        self.font_manager = font_manager
        self.scores = []
        self.restart_button = None
    
    def set_scores(self, scores):
        self.scores = scores
    
    def draw(self, screen):
        overlay = pygame.Surface((screen.get_width(), screen.get_height()), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        pygame.draw.rect(screen, (40, 40, 60), self.rect, border_radius=15)
        pygame.draw.rect(screen, (100, 100, 150), self.rect, 3, border_radius=15)
        
        title = self.font_manager.render_text("游戏结束！", 48, (255, 215, 0))
        title_rect = title.get_rect(centerx=self.rect.centerx, y=self.rect.y + 30)
        screen.blit(title, title_rect)
        
        total_rounds = len(self.scores)
        total_pins = sum(self.scores)
        
        info_text = f"总轮数: {total_rounds}  总击倒瓶数: {total_pins}"
        info = self.font_manager.render_text(info_text, 28, (255, 255, 255))
        info_rect = info.get_rect(centerx=self.rect.centerx, y=self.rect.y + 100)
        screen.blit(info, info_rect)
        
        rounds_per_row = 5
        start_y = self.rect.y + 150
        for i in range(0, len(self.scores), rounds_per_row):
            row_scores = self.scores[i:i + rounds_per_row]
            row_text = ""
            for j, score in enumerate(row_scores):
                round_num = i + j + 1
                if score == 10:
                    row_text += f"第{round_num}轮: 全中(10)  "
                else:
                    row_text += f"第{round_num}轮: {score}瓶  "
            
            score_surface = self.font_manager.render_text(row_text, 22, (200, 200, 200))
            score_rect = score_surface.get_rect(centerx=self.rect.centerx, y=start_y)
            screen.blit(score_surface, score_rect)
            start_y += 35
        
        if not self.restart_button:
            button_x = self.rect.centerx - 100
            button_y = self.rect.bottom - 80
            self.restart_button = Button(
                button_x, button_y, 200, 50, 
                "再来一局", self.font_manager
            )
        
        mouse_pos = pygame.mouse.get_pos()
        self.restart_button.update(mouse_pos)
        self.restart_button.draw(screen)


class StartScreen:
    def __init__(self, screen_width, screen_height, font_manager):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.font_manager = font_manager
        self.start_button = None
    
    def draw(self, screen):
        bg_gradient = pygame.Surface((self.screen_width, self.screen_height))
        for y in range(self.screen_height):
            ratio = y / self.screen_height
            r = int(30 + ratio * 20)
            g = int(40 + ratio * 30)
            b = int(80 + ratio * 40)
            pygame.draw.line(bg_gradient, (r, g, b), (0, y), (self.screen_width, y))
        screen.blit(bg_gradient, (0, 0))
        
        title = self.font_manager.render_text("🎳 保龄球游戏", 64, (255, 215, 0))
        title_rect = title.get_rect(centerx=self.screen_width // 2, y=80)
        screen.blit(title, title_rect)
        
        subtitle = self.font_manager.render_text("BOWLING GAME", 32, (180, 180, 200))
        subtitle_rect = subtitle.get_rect(centerx=self.screen_width // 2, y=title_rect.bottom + 20)
        screen.blit(subtitle, subtitle_rect)
        
        instructions = [
            "游戏玩法说明：",
            "1. 点击并按住鼠标开始蓄力",
            "2. 按住鼠标时移动可调整瞄准方向",
            "3. 松开鼠标投出保龄球",
            "4. 击倒所有球瓶即可获胜！",
            "5. 注意：球碰到两边会掉进沟渠！"
        ]
        
        start_y = 200
        for i, text in enumerate(instructions):
            if i == 0:
                size = 28
                color = (255, 200, 100)
            else:
                size = 22
                color = (200, 200, 200)
            
            text_surface = self.font_manager.render_text(text, size, color)
            text_rect = text_surface.get_rect(centerx=self.screen_width // 2, y=start_y)
            screen.blit(text_surface, text_rect)
            start_y += 40
        
        if not self.start_button:
            button_x = self.screen_width // 2 - 120
            button_y = self.screen_height - 150
            self.start_button = Button(
                button_x, button_y, 240, 60, 
                "开始游戏", self.font_manager,
                bg_color=(34, 139, 34),
                hover_color=(50, 205, 50)
            )
        
        mouse_pos = pygame.mouse.get_pos()
        self.start_button.update(mouse_pos)
        self.start_button.draw(screen)
