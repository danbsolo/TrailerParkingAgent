import pygame as pg
import sys
import random
import numpy as np
from scripts.entities import PlayerEntity
from scripts.header import *
from scripts.utils import *
from math import sin, cos, radians, hypot

#Agent parameters
OBS_DIM = 9                 # how many numbers the agent sees
FRAME_SKIP = 4              # frames per agent decision
MAX_FRAMES = 2400           # 40 seconds at 60 fps, then the agent starts over


STEERING = ["left", "straight", "right"]
PEDALS = ["coast", "throttle", "brake", "reverse"]
N_ACTIONS = len(STEERING) * len(PEDALS)           # how many key combinations it can press


class Game:
    def __init__(self, headless=False):        
        self.headless = headless
        if not headless:  
            pg.init()
            pg.display.set_caption("Car Parking Simulator")
            
            self.screen = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))  # create the window
            self.container = pg.Surface((CONTAINER_WIDTH, CONTAINER_HEIGHT))
            self.clock = pg.time.Clock()
            self.myFont = pg.font.SysFont("Consolas", 50, bold=True)
            imgPath = "entities/car.png"
        else:
            imgPath = None

        self.allAngles = []
        self.allReverseAngles = []

        for angle in range(360):
            angle = radians(angle)
            x = cos(angle)
            y = -sin(angle)
            self.allAngles.append((x, y))
            self.allReverseAngles.append((-x, -y))
        
        self.numAngles = len(self.allAngles)
        self.currentAngle = 0
        
        self.assets = {}
        self.horizontalMovement = {}
        self.verticalMovement = {}

        self.playerId = 0
        self.playerEntity = PlayerEntity(self, self.playerId, "player", (60/CONTAINER_DIVIDER, 480/CONTAINER_DIVIDER), self.allAngles[self.currentAngle], (32, 32), imgPath=imgPath)

        self.throttlePressed = False
        self.reversePressed = False
        self.brakePressed = False
        self.leftPressed = False
        self.rightPressed = False
        self.currentAction = "coast" # Manage the current action the agent is taking.
        self.reset()


    def reset(self):
        self.playerEntity.position = [60/CONTAINER_DIVIDER, 480/CONTAINER_DIVIDER]
        self.playerEntity.gas = 0
        self.currentAngle = 0
        self.playerEntity.setDirection(self.allAngles[self.currentAngle])

        self.spot = (random.uniform(500, 920), random.uniform(80, 400))
        self.spotAngle = random.choice([0, 90, 180, 270])
        self.frames = 0
        self.prevDist = self.distance()
        return self.observe()


    #AGENT OBSERVATION FUNCTIONS
    def distance(self): #Calculates the distance between the car and the parking spot
        x, y = self.playerEntity.position
        return hypot(self.spot[0] - (x + 16), self.spot[1] - (y + 16))


    def headingError(self): #Checks how far off the car's angle is from the angle of the parking spot
        return abs((self.currentAngle - self.spotAngle + 180) % 360 - 180)


    def isParked(self): #Checks if the car is parked in the spot, based on distance, heading error, and speed
        acceptedDistanceError = 12
        acceptedHeadingError = 15
        acceptedSpeed = 0.5
        return self.distance() < acceptedDistanceError and self.headingError() < acceptedHeadingError and self.playerEntity.gas < acceptedSpeed


    def observe(self):
        x, y = self.playerEntity.position 
        hx, hy = self.allAngles[self.currentAngle]
        rel = radians(self.currentAngle - self.spotAngle)
        #Networks work better with numbers between -1 and 1 thats why we normalize the values.
        return np.array([
            (self.spot[0] - x - 16) / CONTAINER_WIDTH,
            (self.spot[1] - y - 16) / CONTAINER_HEIGHT,
            x / CONTAINER_WIDTH * 2 - 1, 
            y / CONTAINER_HEIGHT * 2 - 1,
            hx, hy,
            cos(rel), sin(rel),
            self.playerEntity.gas / 5,
        ])

    
    #THIS IS WHAT THE AGENT WILL CALL TO TAKE AN ACTION
    def step(self, action):
        # turn the action number into a agents real move
        steering = STEERING[action // len(PEDALS)]
        pedal = PEDALS[action % len(PEDALS)]

        # press the same keys the keyboard would
        self.leftPressed = steering == "left"
        self.rightPressed = steering == "right"
        self.throttlePressed = pedal == "throttle"
        self.brakePressed = pedal == "brake"

        hitWall = False
        for i in range(FRAME_SKIP):
            self.update()
            self.frames += 1
            x, y = self.playerEntity.position
            if x <= 0 or y <= 0 or x >= CONTAINER_WIDTH - 32 or y >= CONTAINER_HEIGHT - 32:
                hitWall = True

        dist = self.distance()
        reward = (self.prevDist - dist) / 10 - 0.01
        self.prevDist = dist

        parked = self.isParked()
        if parked:
            reward += 100
        if hitWall:
            reward -= 50
        done = parked or hitWall or self.frames >= MAX_FRAMES
        return self.observe(), reward, done, parked


    def update(self):
        if self.leftPressed or self.rightPressed:
            potentialAngle = (self.currentAngle + self.leftPressed - self.rightPressed)
            if potentialAngle < 0:
                potentialAngle = self.numAngles -1
            elif potentialAngle >= self.numAngles:
                potentialAngle = 0

            if self.playerEntity.setDirection(self.allAngles[potentialAngle]):
                self.currentAngle = potentialAngle

        # adjust speed based on current action
        if self.throttlePressed:
            self.playerEntity.throttle()
            self.currentAction = "throttle"
        elif self.reversePressed:
            self.playerEntity.reverse()
            self.currentAction = "reverse"
        elif self.brakePressed:
            self.playerEntity.brake()
            self.currentAction = "brake"
        else: 
            self.playerEntity.coast()
            self.currentAction = "coast"

        # update player entity
        self.playerEntity.update()

    def draw(self, fps=60):
        # reset screen
        self.container.fill((14, 140, 160))

        #parking spot
        spot = pg.Rect(0, 0, 48, 48)
        spot.center = (int(self.spot[0]), int(self.spot[1]))
        pg.draw.rect(self.container, (250, 210, 60), spot, 3)
        fx, fy = self.allAngles[self.spotAngle]
        pg.draw.line(self.container, (250, 210, 60), spot.center,
                     (spot.centerx + fx * 20, spot.centery + fy * 22), 3)

        # write text
        self.container.blit(self.myFont.render(f"{self.currentAngle:03d}° {self.currentAction}", True, (0, 0, 0)), (30, 30))

        # update and render player entity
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
        self.screen.blit(pg.transform.scale(self.container, (SCREEN_WIDTH, SCREEN_HEIGHT)), (0, 0))
        pg.display.update()  # update the display with any changes
        self.clock.tick(60)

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
                        self.reversePressed = True
                    elif event.key == pg.K_x:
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
                        self.reversePressed = False
                    elif event.key == pg.K_x:
                        self.brakePressed = False

            self.update()

            if self.isParked():
                print("parked!")
                self.reset()

            self.draw()

if __name__ == "__main__":
    Game().run()