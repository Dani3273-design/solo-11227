import pygame
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kernel.engine import SoundManager, AnimationManager
from kernel.ui import FontManager, StartScreen, ResultScreen, PowerBar, AimLine, ScorePanel
from kernel.control import GameEngine, GameController


SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60


class GameState:
    START = 'start'
    PLAYING = 'playing'
    RESULT = 'result'


class BowlingGame:
    def __init__(self):
        pygame.init()
        
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("保龄球游戏 - Bowling Game")
        
        self.clock = pygame.time.Clock()
        self.font_manager = FontManager()
        self.sound_manager = SoundManager()
        self.animation_manager = AnimationManager()
        
        self.sound_manager.initialize()
        
        self.game_state = GameState.START
        
        self.start_screen = StartScreen(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_manager)
        
        self.game_engine = None
        self.game_controller = None
        self.power_bar = None
        self.aim_line = None
        self.score_panel = None
        
        self.result_screen = ResultScreen(
            SCREEN_WIDTH // 2 - 300, SCREEN_HEIGHT // 2 - 250,
            600, 500, self.font_manager
        )
        
        self.scores = []
        self.current_round = 1
    
    def _init_game_objects(self):
        self.game_engine = GameEngine(
            SCREEN_WIDTH, SCREEN_HEIGHT, 
            self.animation_manager, self.sound_manager
        )
        
        self.power_bar = PowerBar(
            SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT - 80,
            400, 30
        )
        
        self.aim_line = AimLine(SCREEN_WIDTH // 2, SCREEN_HEIGHT * 0.85 - 50)
        
        self.score_panel = ScorePanel(20, 20, self.font_manager)
        self.score_panel.current_round = self.current_round
        
        self.game_controller = GameController(
            self.game_engine, self.power_bar, 
            self.aim_line, self.sound_manager
        )
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                mouse_pressed = pygame.mouse.get_pressed()
                
                if self.game_state == GameState.START:
                    if self.start_screen.start_button.is_clicked(mouse_pos, mouse_pressed):
                        self._init_game_objects()
                        self.game_state = GameState.PLAYING
                        self.scores = []
                        self.current_round = 1
                
                elif self.game_state == GameState.RESULT:
                    if self.result_screen.restart_button:
                        if self.result_screen.restart_button.is_clicked(mouse_pos, mouse_pressed):
                            self._init_game_objects()
                            self.game_state = GameState.PLAYING
                            self.scores = []
                            self.current_round = 1
        
        return True
    
    def update(self):
        self.animation_manager.update()
        
        if self.game_state == GameState.PLAYING:
            result = self.game_controller.update()
            
            if result == 'round_complete':
                pins_down = self.game_engine.reset_for_new_round()
                
                if pins_down == 10 and len(self.game_engine.pins) == 0:
                    self.sound_manager.play_strike()
                
                self.scores.append(pins_down)
                self.score_panel.add_score(pins_down)
                
                if self.game_engine.all_pins_fallen():
                    self.game_state = GameState.RESULT
                    self.result_screen.set_scores(self.scores)
                else:
                    self.current_round += 1
                    self.score_panel.current_round = self.current_round
                    self.game_controller.reset_for_new_round()
    
    def draw(self):
        if self.game_state == GameState.START:
            self.start_screen.draw(self.screen)
        
        elif self.game_state == GameState.PLAYING:
            self._draw_background()
            self.game_engine.draw(self.screen)
            self.power_bar.draw(self.screen)
            self.aim_line.draw(self.screen)
            self.score_panel.draw(self.screen)
            
            self._draw_instructions()
        
        elif self.game_state == GameState.RESULT:
            self._draw_background()
            self.game_engine.draw(self.screen)
            self.result_screen.draw(self.screen)
        
        pygame.display.flip()
    
    def _draw_background(self):
        bg_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        bg_surface.fill((40, 40, 60))
        
        pygame.draw.rect(bg_surface, (30, 30, 50), 
                        (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT * 0.15))
        pygame.draw.rect(bg_surface, (30, 30, 50), 
                        (0, SCREEN_HEIGHT * 0.85, SCREEN_WIDTH, SCREEN_HEIGHT * 0.15))
        
        self.screen.blit(bg_surface, (0, 0))
    
    def _draw_instructions(self):
        state = self.game_controller.get_state()
        
        if state == 'idle':
            text = "点击鼠标开始蓄力"
        elif state == 'charging':
            text = "按住鼠标蓄力，移动调整方向，松开投球"
        else:
            text = "球正在滚动中..."
        
        text_surface = self.font_manager.render_text(text, 20, (150, 150, 180))
        text_rect = text_surface.get_rect(centerx=SCREEN_WIDTH // 2, y=SCREEN_HEIGHT - 110)
        self.screen.blit(text_surface, text_rect)
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            
            self.update()
            
            self.draw()
            
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()


def main():
    game = BowlingGame()
    game.run()


if __name__ == '__main__':
    main()
