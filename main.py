import pygame as pg
import sys
from scripts.entities import PlayerEntity
from scripts.header import *
from scripts.utils import *


class Game:
    def __init__(self):        
        pg.init()
        pg.display.set_caption("Car Parking Simulator")
        
        self.screen = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))  # create the window
        self.container = pg.Surface((SCREEN_WIDTH/CONTAINER_DIVIDER, SCREEN_HEIGHT/CONTAINER_DIVIDER))
        self.clock = pg.time.Clock()
        
        self.assets = {}
        
        self.horizontalMovement = {}
        self.verticalMovement = {}

        self.playerId = 0
        self.playerEntity = PlayerEntity(self, self.playerId, "player", (60/CONTAINER_DIVIDER, 480/CONTAINER_DIVIDER), (32, 32), imgPath='entities/car.png')

        self.myFont = pg.font.SysFont(os.path.splitext(pg.font.get_default_font())[0], 50, bold=True)

        self.intercardinalDirections = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
        
        diagonalSpeed = 1 / (2 ** 0.5)
        
        self.intercardinalDirectionValues = [
            (0, -1),
            (diagonalSpeed, -diagonalSpeed),
            (1, 0),
            (diagonalSpeed, diagonalSpeed),
            (0, 1),
            (-diagonalSpeed, diagonalSpeed),
            (-1, 0),
            (-diagonalSpeed, -diagonalSpeed)
        ]

        self.numberOfDirections = len(self.intercardinalDirectionValues)
        self.currentDirectionIndex = 0

        self.playerEntity.setDirection(self.intercardinalDirectionValues[self.currentDirectionIndex])

        self.throttlePressed = False
        self.brakePressed = False

    def run(self):
        while True:
            self.container.fill((14, 140, 160))  # resets screen

            self.container.blit(self.myFont.render(self.intercardinalDirections[self.currentDirectionIndex], True, (0, 0, 0)), (30, 30))

            self.playerEntity.update()
            self.playerEntity.render(self.container)

            for event in pg.event.get():  # get user input
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()

                if event.type == pg.KEYDOWN:  # key pressed
                    if event.key == pg.K_UP:
                        self.throttlePressed = True
                    elif event.key == pg.K_DOWN:
                        self.brakePressed = True

                if event.type == pg.KEYUP:  # key released
                    if event.key == pg.K_LEFT:
                        if self.currentDirectionIndex == 0:
                            self.currentDirectionIndex = self.numberOfDirections - 1
                        else:
                            self.currentDirectionIndex = self.currentDirectionIndex - 1 
                        self.playerEntity.setDirection(self.intercardinalDirectionValues[self.currentDirectionIndex])
                    
                    elif event.key == pg.K_RIGHT:
                        self.currentDirectionIndex = (self.currentDirectionIndex + 1) % self.numberOfDirections
                        self.playerEntity.setDirection(self.intercardinalDirectionValues[self.currentDirectionIndex])

                    elif event.key == pg.K_UP:
                        self.throttlePressed = False
                    
                    elif event.key == pg.K_DOWN:
                        self.brakePressed = False

            if self.throttlePressed:
                self.playerEntity.addThrottle()
            elif self.brakePressed:
                self.playerEntity.brake()
            else: 
                self.playerEntity.reduceThrottle()

            self.screen.blit(pg.transform.scale(self.container, (SCREEN_WIDTH, SCREEN_HEIGHT)))
            pg.display.update()  # update the display with any changes
            self.clock.tick(60)


if __name__ == "__main__":
    Game().run()