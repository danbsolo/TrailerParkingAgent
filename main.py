import pygame as pg
import sys
from scripts.entities import PlayerEntity
from scripts.header import *
from scripts.utils import *
from math import sin, cos, radians


class Game:
    def __init__(self):        
        pg.init()
        pg.display.set_caption("Car Parking Simulator")
        
        self.screen = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))  # create the window
        self.container = pg.Surface((CONTAINER_WIDTH, CONTAINER_HEIGHT))
        self.clock = pg.time.Clock()
        
        self.assets = {}
        
        self.horizontalMovement = {}
        self.verticalMovement = {}

        self.playerId = 0
        self.playerEntity = PlayerEntity(self, self.playerId, "player", (60/CONTAINER_DIVIDER, 480/CONTAINER_DIVIDER), (32, 32), imgPath='entities/car.png')

        self.myFont = pg.font.SysFont("Consolas", 50, bold=True) # os.path.splitext(pg.font.get_default_font())[0]

        self.allAngles = []

        for angle in range(360):
            angle = radians(angle)
            self.allAngles.append((cos(angle), -sin(angle)))
        
        self.numAngles = len(self.allAngles)
        self.currentAngle = 0

        self.playerEntity.setDirection(self.allAngles[self.currentAngle])

        self.throttlePressed = False
        self.brakePressed = False
        self.leftPressed = False
        self.rightPressed = False


    def run(self):
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()

                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_UP:
                        self.throttlePressed = True
                    elif event.key == pg.K_DOWN:
                        self.brakePressed = True
                    elif event.key == pg.K_LEFT:
                        self.leftPressed = True
                    elif event.key == pg.K_RIGHT:
                        self.rightPressed = True
                    elif event.key == pg.K_ESCAPE:
                        pg.quit()
                        sys.exit()

                if event.type == pg.KEYUP:
                    if event.key == pg.K_LEFT:
                        self.leftPressed = False
                    elif event.key == pg.K_RIGHT:
                        self.rightPressed = False
                    elif event.key == pg.K_UP:
                        self.throttlePressed = False
                    elif event.key == pg.K_DOWN:
                        self.brakePressed = False

            # calculate angle
            self.currentAngle = (self.currentAngle + self.leftPressed - self.rightPressed)
            if self.currentAngle < 0:
                self.currentAngle = self.numAngles -1
            elif self.currentAngle >= self.numAngles:
                self.currentAngle = 0
            self.playerEntity.setDirection(self.allAngles[self.currentAngle])

            # adjust speed based on current action
            if self.throttlePressed:
                self.playerEntity.throttle()
                currentAction = "throttle"
            elif self.brakePressed:
                self.playerEntity.brake()
                currentAction = "brake"
            else: 
                self.playerEntity.coast()
                currentAction = "coast"

            # reset screen
            self.container.fill((14, 140, 160))

            # write text
            self.container.blit(self.myFont.render(f"{self.currentAngle:03d}° {currentAction}", True, (0, 0, 0)), (30, 30))

            # update and render player entity
            self.playerEntity.update()
            self.playerEntity.render(self.container)

            # draw square where player is headed
            x, y = self.allAngles[self.currentAngle]
            magnitude = 80
            playerPosition = self.playerEntity.position
            playerSize = self.playerEntity.size
            rectLength = 15
            pg.draw.rect(self.container, (0, 0, 0), (playerPosition[0] + (x * magnitude) + playerSize[0]/2 -rectLength/2, 
                                                     playerPosition[1] + (y * magnitude) + playerSize[1]/2 -rectLength/2,
                                                     rectLength,
                                                     rectLength))

            # render container onto screen
            self.screen.blit(pg.transform.scale(self.container, (SCREEN_WIDTH, SCREEN_HEIGHT)))
            pg.display.update()  # update the display with any changes
            self.clock.tick(60)


if __name__ == "__main__":
    Game().run()