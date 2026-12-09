import sys
import random
import numpy as np
from scripts.entities import PlayerEntity, TrailerEntity
from scripts.header import *
from scripts.utils import *
from math import sin, cos, radians, hypot
import asyncio
import pygame as pg

#Agent parameters
OBS_DIM = 16                # how many numbers the agent sees (9 car + 4 wall rays + 3 trailer)
FRAME_SKIP = 4              # frames per agent decision
MAX_FRAMES = 2400           # 40 seconds at 60 fps, then the agent starts over

RAY_LENGTH = 200            # how far (pixels) the agent can "see" walls

APPROACH_DISTANCE = 160     # how far in front of the spot's center the approach point is (just outside the opening)
APPROACH_RADIUS = 30        # how close the car must get to the approach point before targeting the spot
APPROACH_HEADING_ERROR = 60 # the trailer must be at least this lined up for the approach point to count
TURN_RANGE = 200            # within this distance of the approach point, the agent is rewarded for lining up the trailer
TURN_REWARD = 10            # how much lining up the trailer near the approach point is worth


STEERING = ["left", "straight", "right"]
PEDALS = ["coast", "throttle", "reverse", "brake"]
N_ACTIONS = len(STEERING) * len(PEDALS)           # how many key combinations it can press

POINTER_MAGNITUDE = 80
POINTER_RECT_LENGTH = 15

ACCEPTED_DISTANCE_ERROR = 60 # was 30
ACCEPTED_HEADING_ERROR = 45

PARKING_SPOT_SIZE_X = 96
PARKING_SPOT_SIZE_Y = 96


class Game:
    def __init__(self, headless=False):        
        self.headless = headless
        if not headless:  
            pg.init()
            pg.display.set_caption("Car Parking Simulator")
            
            self.screen = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))  # create the window
            self.container = pg.Surface((CONTAINER_WIDTH, CONTAINER_HEIGHT))
            self.clock = pg.time.Clock()
            self.myFont = pg.font.Font(os.path.join("data", "fonts", "Consolas.ttf"), 50) #pg.font.SysFont("Consolas", 50, bold=True)
            imgPath = "entities/car.png"
            trailerImgPath = "entities/trailer.png"

            pg.mixer.init()
            self.coinSound = pg.mixer.Sound(os.path.join("data", "sounds", "pickupCoin.ogg"))
            self.coinSound.set_volume(0.2)
            self.crashSound = pg.mixer.Sound(os.path.join("data", "sounds", "crash.ogg"))
            self.crashSound.set_volume(0.2)
        else:
            imgPath = None
            trailerImgPath = None

        self.allAngles = []

        for angle in range(360):
            angle = radians(angle)
            x = cos(angle)
            y = -sin(angle)
            self.allAngles.append((x, y))
        
        self.numAngles = len(self.allAngles)
        
        self.assets = {}
        self.horizontalMovement = {}
        self.verticalMovement = {}

        self.playerEntity = PlayerEntity(self, 0, "player", (100, 240), 0, size=(32, 32), imgPath=imgPath)
        self.trailerEntity = TrailerEntity(self, 1, "trailer", (0, 0), (64, 32), self.playerEntity, imgPath=trailerImgPath)

        self.throttlePressed = False
        self.reversePressed = False
        self.brakePressed = False
        self.leftPressed = False
        self.rightPressed = False
        self.currentAction = "coast" # Manage the current action the agent is taking.

        self.walls = []
        
        self.reset(0)
        
        

    def reset(self, reason=0):
        # REASON:
        ## 0 = neutral
        ## 1 = parked
        ## -1 = collided

        if reason == 1:
            self.coinSound.play()
        elif reason == -1:
            self.crashSound.play()

        self.playerEntity.reset()
        self.trailerEntity.reset()

        self.spot = (random.uniform(500, 725), random.uniform(230, 310))
        self.spotAngle = random.choice([0, 90, 180, 270])
        self.frames = 0
        self.reachedApproach = False
        self.prevScore = self.parkingScore()

        # NOTE: vision is to randomly add walls. Static for now.
        self.walls.clear()

        # border walls
        self.walls.append(pg.Rect(0, 0, CONTAINER_WIDTH, 5))
        self.walls.append(pg.Rect(0, 0, 5, CONTAINER_HEIGHT))
        self.walls.append(pg.Rect(0, CONTAINER_HEIGHT-5, CONTAINER_WIDTH, 5))
        self.walls.append(pg.Rect(CONTAINER_WIDTH-5, 0, 5, CONTAINER_HEIGHT))

        # walls around parking spot
        if self.spotAngle in [0, 270, 180]: # top wall
            self.walls.append(pg.Rect(self.spot[0]-(PARKING_SPOT_SIZE_X/2), self.spot[1]-(PARKING_SPOT_SIZE_Y/2)-10, PARKING_SPOT_SIZE_X, 10))
        if self.spotAngle in [180, 90, 270]: # right wall
            self.walls.append(pg.Rect(self.spot[0]+(PARKING_SPOT_SIZE_X/2), self.spot[1]-(PARKING_SPOT_SIZE_Y/2), 10, PARKING_SPOT_SIZE_Y))
        if self.spotAngle in [0, 180, 90]: # bottom wall
            self.walls.append(pg.Rect(self.spot[0]-(PARKING_SPOT_SIZE_X/2), self.spot[1]+(PARKING_SPOT_SIZE_Y/2), PARKING_SPOT_SIZE_X, 10))
        if self.spotAngle in [90, 0, 270]: # left wall
            self.walls.append(pg.Rect(self.spot[0]-(PARKING_SPOT_SIZE_X/2)-10, self.spot[1]-(PARKING_SPOT_SIZE_Y/2), 10, PARKING_SPOT_SIZE_Y))

        return self.observe()


    #AGENT OBSERVATION FUNCTIONS
    def trailerCenter(self):
        tr = self.trailerEntity
        return (tr.position[0] + tr.size[0] / 2, tr.position[1] + tr.size[1] / 2)

    def distance(self): #Calculates the distance between the trailer and the parking spot (the trailer goes in first)
        x, y = self.trailerCenter()
        return hypot(self.spot[0] - x, self.spot[1] - y)


    def headingError(self): #Checks how far off the car's angle is from the angle of the parking spot
        diff = abs(self.playerEntity.getAngle() - self.spotAngle) % 360
        return min(diff, 360 - diff)

    #Same as headingError but for the trailer
    def trailerHeadingError(self):
        diff = abs(self.trailerEntity.angle - self.spotAngle) % 360
        return min(diff, 360 - diff)


    def hitchAngle(self):
        return (self.trailerEntity.angle - self.playerEntity.getAngle() + 180) % 360 - 180


    def castRay(self, start, direction):
        x, y = start
        end = (x + direction[0] * RAY_LENGTH, y + direction[1] * RAY_LENGTH)
        closest = RAY_LENGTH
        for wall in self.walls:
            hit = wall.clipline(start, end)
            if hit:
                for px, py in hit:
                    closest = min(closest, hypot(px - x, py - y))
        return closest / RAY_LENGTH


    def wallRays(self):
        car = self.playerEntity
        carCenter = (car.position[0] + car.size[0] / 2, car.position[1] + car.size[1] / 2)
        front = self.castRay(carCenter, self.allAngles[car.getAngle()])
        tr = self.trailerEntity
        trCenter = (tr.position[0] + tr.size[0] / 2, tr.position[1] + tr.size[1] / 2)
        back = self.castRay(trCenter, (-tr.forward.x, -tr.forward.y))
        left = self.castRay(carCenter, self.allAngles[(car.getAngle() + 90) % 360])
        right = self.castRay(carCenter, self.allAngles[(car.getAngle() - 90) % 360])

        return front, back, left, right


    def isParked(self):
        return self.distance() < ACCEPTED_DISTANCE_ERROR and self.trailerHeadingError() < ACCEPTED_HEADING_ERROR and not self.playerEntity.isMoving()


    def hasCollided(self): # Checks if the car has collided with another entity, like a wall
        return (self.playerEntity.rect.collidelist(self.walls) != -1) or (self.trailerEntity.rect.collidelist(self.walls) != -1)

    
    def approachPoint(self):
        fx, fy = self.allAngles[self.spotAngle]
        return (self.spot[0] + fx * APPROACH_DISTANCE, self.spot[1] + fy * APPROACH_DISTANCE)

    def approachDistance(self):
        ax, ay = self.approachPoint()
        x, y = self.trailerCenter()
        return hypot(ax - x, ay - y)

     # Once the trailer is close to the approach point AND facing the right way, switch the target to the spot itself
    def updateApproach(self):
        if not self.reachedApproach:
            if self.approachDistance() < APPROACH_RADIUS and self.trailerHeadingError() < APPROACH_HEADING_ERROR:
                self.reachedApproach = True


    def pathDistance(self):
        if self.reachedApproach:
            return self.distance()
        return self.approachDistance() + APPROACH_DISTANCE


    def parkingScore(self):
        dist = self.pathDistance()
        near = max(0, 1 - dist / 120) #how close
        lined_up = (1 + cos(radians(self.trailerHeadingError()))) / 2
        slow = 1 - abs(self.playerEntity.gas) / 5# correct speed
        straight = 1 - abs(self.hitchAngle()) / self.trailerEntity.maxHitchAngle # 1 = straight, 0 = jackknifed

        if self.reachedApproach:
            nearApproach = 1
        else:
            nearApproach = max(0, 1 - self.approachDistance() / TURN_RANGE)
        turning = TURN_REWARD * nearApproach * lined_up

        # multiplied (not added) so being close and slow only pays when the trailer is lined up
        return -dist / 10 + 10 * near * lined_up * (1 + slow) + 3 * straight + turning

    def observe(self):
        x, y = self.playerEntity.position 
        hx, hy = self.allAngles[self.playerEntity.getAngle()]
        rel = radians(self.playerEntity.getAngle() - self.spotAngle)
        front, back, left, right = self.wallRays()

        trel = radians(self.trailerEntity.angle - self.spotAngle)

        #Networks work better with numbers between -1 and 1 thats why we normalize the values.
        return np.array([
            (self.spot[0] - x - 16) / CONTAINER_WIDTH,
            (self.spot[1] - y - 16) / CONTAINER_HEIGHT,
            x / CONTAINER_WIDTH * 2 - 1, 
            y / CONTAINER_HEIGHT * 2 - 1,
            hx, hy,
            cos(rel), sin(rel),
            self.playerEntity.gas / 5,
            front,
            back,
            left,
            right,
            cos(trel), sin(trel),
            self.hitchAngle() / self.trailerEntity.maxHitchAngle,
        ])

    def trailerScore(self):
        return 20 + 10 * (1 - self.trailerHeadingError() / 180)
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
        self.reversePressed = pedal == "reverse"
        hitWall = False

        for i in range(FRAME_SKIP):
            self.update()
            self.frames += 1
            if self.hasCollided():
                hitWall = True

        self.updateApproach()
        score = self.parkingScore()
        reward = score - self.prevScore - 0.01
        self.prevScore = score

        parked = self.isParked()
        if parked:
            reward += self.trailerScore()
        cx, cy = self.playerEntity.position
        carDistance = hypot(self.spot[0] - (cx + 16), self.spot[1] - (cy + 16))
        inSpot = min(self.distance(), carDistance) < PARKING_SPOT_SIZE_X / 2
        wrongWay = inSpot and self.trailerHeadingError() > 90

        if hitWall or wrongWay:
            reward -= 10
        done = parked or hitWall or wrongWay or self.frames >= MAX_FRAMES
        return self.observe(), reward, done, parked


    def update(self):
        # adjust angle
        if self.leftPressed or self.rightPressed:
            if self.playerEntity.isInDrive():
                self.playerEntity.setAngle((self.playerEntity.getAngle() + self.leftPressed - self.rightPressed))
            else:
                self.playerEntity.setAngle((self.playerEntity.getAngle() - self.leftPressed + self.rightPressed))

        # adjust speed based on current action
        if self.throttlePressed and self.playerEntity.isInDrive():
            self.playerEntity.throttle()
            self.currentAction = "throttle"
        elif self.reversePressed and self.playerEntity.isInReverse():
            self.playerEntity.reverse()
            self.currentAction = "reverse"
        elif self.brakePressed:
            self.playerEntity.brake()
            self.currentAction = "brake"
        else: 
            self.playerEntity.coast()
            self.currentAction = "coast"

        self.playerEntity.update()

        #########
        self.trailerEntity.update()


    def render(self, fps=FPS):
        # reset screen
        self.container.fill((14, 140, 160))

        # parking spot
        spot = pg.Rect(0, 0, PARKING_SPOT_SIZE_X, PARKING_SPOT_SIZE_Y)
        spot.center = (int(self.spot[0]), int(self.spot[1]))
        pg.draw.rect(self.container, (250, 210, 60), spot, 3)
        fx, fy = self.allAngles[self.spotAngle]
        pg.draw.line(self.container, (250, 210, 60), spot.center,
                     (spot.centerx + fx * 20, spot.centery + fy * 22), 3)

        # approach point (white = still heading there, grey = reached, now targeting the spot)
        ax, ay = self.approachPoint()
        approachColor = (120, 120, 120) if self.reachedApproach else (255, 255, 255)
        pg.draw.circle(self.container, approachColor, (int(ax), int(ay)), APPROACH_RADIUS, 1)

        # write text
        self.container.blit(self.myFont.render(f"{self.playerEntity.getAngle():03d}° {self.currentAction}", True, (0, 0, 0)), (30, 30))

        # update and render entities
        self.playerEntity.render(self.container)
        self.trailerEntity.render(self.container)

        #####
        for wall in self.walls:
            pg.draw.rect(self.container, (158, 51, 51), wall)

        front, back, left, right = self.wallRays()
        car, tr = self.playerEntity, self.trailerEntity
        cc = (car.position[0] + car.size[0] / 2, car.position[1] + car.size[1] / 2)
        fx, fy = self.allAngles[car.getAngle()]
        pg.draw.line(self.container, (0, 255, 0), cc,
                     (cc[0] + fx * front * RAY_LENGTH, cc[1] + fy * front * RAY_LENGTH), 2)

        tc = (tr.position[0] + tr.size[0] / 2, tr.position[1] + tr.size[1] / 2)
        pg.draw.line(self.container, (255, 0, 255), tc,
                     (tc[0] - tr.forward.x * back * RAY_LENGTH, tc[1] - tr.forward.y * back * RAY_LENGTH), 2)

        for sideDist, offset in ((left, 90), (right, -90)):
            sx, sy = self.allAngles[(car.getAngle() + offset) % 360]
            pg.draw.line(self.container, (255, 255, 0), cc,
                         (cc[0] + sx * sideDist * RAY_LENGTH, cc[1] + sy * sideDist * RAY_LENGTH), 2)


        # draw square where player is headed
        x, y = self.allAngles[self.playerEntity.getAngle()]
        pg.draw.rect(self.container, (0, 0, 0), (self.playerEntity.position[0] + (x * POINTER_MAGNITUDE) + self.playerEntity.size[0]/2 -POINTER_RECT_LENGTH/2, 
                                                    self.playerEntity.position[1] + (y * POINTER_MAGNITUDE) + self.playerEntity.size[1]/2 -POINTER_RECT_LENGTH/2,
                                                    POINTER_RECT_LENGTH,
                                                    POINTER_RECT_LENGTH))

        # render container onto screen
        self.screen.blit(pg.transform.scale(self.container, (SCREEN_WIDTH, SCREEN_HEIGHT)), (0, 0))
        pg.display.update()  # update the display with any changes
        self.clock.tick(fps)



    async def run(self):
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()

                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_LEFT:
                        self.leftPressed = True
                    elif event.key == pg.K_RIGHT:
                        self.rightPressed = True
                    elif event.key == pg.K_UP:
                        self.throttlePressed = True
                    elif event.key == pg.K_DOWN:
                        self.reversePressed = True
                    elif event.key == pg.K_x:
                        self.brakePressed = True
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
            self.updateApproach()

            if self.isParked():
                self.reset(1)
            elif self.hasCollided():
                self.reset(-1)

            # NOTE: If headless, probably shouldn't render
            self.render()
            
            await asyncio.sleep(0)

game = Game()
asyncio.run(game.run())
