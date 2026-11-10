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
        self.playerEntity = PlayerEntity(self, self.playerId, "player", (60/CONTAINER_DIVIDER, 480/CONTAINER_DIVIDER), (8, 15), imgPath='entities/player.png', convert=False, colorKey=False)


    def run(self):
        while True:
            self.container.fill((14, 140, 160))  # resets screen

            self.playerEntity.update()
            self.playerEntity.render(self.container)

            speed = 4

            for event in pg.event.get():  # get user input
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()

                if event.type == pg.KEYDOWN:  # key pressed
                    if event.key == pg.K_LEFT:
                        self.horizontalMovement[self.playerId][0] = speed
                    elif event.key == pg.K_RIGHT:
                        self.horizontalMovement[self.playerId][1] = speed
                    elif event.key == pg.K_UP:
                        self.verticalMovement[self.playerId][0] = speed
                    elif event.key == pg.K_DOWN:
                        self.verticalMovement[self.playerId][1] = speed

                if event.type == pg.KEYUP:  # key released
                    if event.key == pg.K_LEFT:
                        self.horizontalMovement[self.playerId][0] = 0
                    elif event.key == pg.K_RIGHT:
                        self.horizontalMovement[self.playerId][1] = 0
                    elif event.key == pg.K_UP:
                        self.verticalMovement[self.playerId][0] = 0
                    elif event.key == pg.K_DOWN:
                        self.verticalMovement[self.playerId][1] = 0

            self.screen.blit(pg.transform.scale(self.container, (SCREEN_WIDTH, SCREEN_HEIGHT)))
            pg.display.update()  # update the display with any changes
            self.clock.tick(60)


if __name__ == "__main__":
    Game().run()