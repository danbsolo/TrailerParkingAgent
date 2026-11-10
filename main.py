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

        # N, NE, E, SE, S, SW, W, NW
        diagonalSpeed = 1 / (2 ** 0.5)
        self.directions = [
            (0, -1),
            (diagonalSpeed, -diagonalSpeed),
            (1, 0),
            (diagonalSpeed, diagonalSpeed),
            (0, 1),
            (-diagonalSpeed, diagonalSpeed),
            (-1, 0),
            (-diagonalSpeed, -diagonalSpeed)
        ]
        self.numberOfDirections = len(self.directions)
        self.currentDirection = 0

        self.playerEntity.setDirection(self.directions[self.currentDirection])

    def run(self):
        while True:
            self.container.fill((14, 140, 160))  # resets screen

            self.playerEntity.update()
            self.playerEntity.render(self.container)

            for event in pg.event.get():  # get user input
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()

                if event.type == pg.KEYDOWN:  # key pressed
                    if event.key == pg.K_UP:
                        self.playerEntity.setThrottle(3)

                if event.type == pg.KEYUP:  # key released
                    if event.key == pg.K_LEFT:
                        if self.currentDirection == 0:
                            self.currentDirection = self.numberOfDirections - 1
                        else:
                            self.currentDirection = self.currentDirection - 1 
                        self.playerEntity.setDirection(self.directions[self.currentDirection])
                    
                    elif event.key == pg.K_RIGHT:
                        self.currentDirection = (self.currentDirection + 1) % self.numberOfDirections
                        self.playerEntity.setDirection(self.directions[self.currentDirection])

                    elif event.key == pg.K_UP:
                        self.playerEntity.setThrottle(0)

            self.screen.blit(pg.transform.scale(self.container, (SCREEN_WIDTH, SCREEN_HEIGHT)))
            pg.display.update()  # update the display with any changes
            self.clock.tick(60)


if __name__ == "__main__":
    Game().run()