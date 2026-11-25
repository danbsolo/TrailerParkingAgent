from scripts.utils import loadImage
from scripts.header import *
import math


class PhysicsEntity:
    def __init__(self, game, id, entityType, position, size, velocity=[0, 0], imgPath=None, convert=True, colorKey=(0, 0, 0)):
        self.game = game
        self.id = id
        self.entityType = entityType
        self.position = list(position)  # list() makes a new reference to a new list
        self.size = size
        self.velocity = velocity
        self.collisions = {"up": False, "down": False, "left": False, "right": False}

        # Load image if applicable
        if imgPath:
            self.img = loadImage(imgPath, convert, colorKey, self.size)
            self.game.assets[self.id] = self.img
        
        # Add to game collections
        self.game.horizontalMovement[self.id] = 0
        self.game.verticalMovement[self.id] = 0


    def update(self):
        self.position[0] += self.game.horizontalMovement[self.id] + self.velocity[0]
        self.position[1] += self.game.verticalMovement[self.id] + self.velocity[1]


    def render(self, destinationSurface):
        destinationSurface.blit(self.img, self.position)


class PlayerEntity(PhysicsEntity):
    def __init__(self, game, id, entityType, position, initialAngle, size=None, velocity=[0, 0], imgPath=None, convert=True, colorKey=(0, 0, 0)):
        PhysicsEntity.__init__(self, game, id, entityType, position, size, velocity, imgPath, convert, colorKey)
        self.gas = 0
        self.currentSpeedX = 0
        self.currentSpeedY = 0
        self.initialPosition = list(position)
        self.initialAngle = initialAngle
        self.angle = initialAngle
        self.game.horizontalMovement[self.id], self.game.verticalMovement[self.id] = self.game.allAngles[initialAngle]

    def reset(self):
        self.gas = 0
        self.currentSpeedX = 0
        self.currentSpeedY = 0
        self.setAngleForce(self.initialAngle)
        self.position = list(self.initialPosition)

    def throttle(self):
        self.gas = min(5, self.gas + 0.05)

    def reverse(self):
        self.gas = max(-1, self.gas - 0.05)

    def brake(self):
        self.gas = max(0, self.gas - 0.08)

    def coast(self):
        if self.gas > 0:
            self.forwardCoast()
        elif self.gas < 0:
            self.reverseCoast()

    def forwardCoast(self):
        self.gas = max(0, self.gas - 0.03)

    def reverseCoast(self):
        self.gas = min(0, self.gas + 0.03)

    def getAngle(self):
        return self.angle

    def setAngle(self, angle):
        if not self.isMoving():
            return

        if angle < 0:
            angle = self.game.numAngles -1
        elif angle >= self.game.numAngles:
            angle = 0

        self.setAngleForce(angle)

    def setAngleForce(self, angle):
        self.angle = angle
        self.game.horizontalMovement[self.id], self.game.verticalMovement[self.id] = self.game.allAngles[angle]

    def isMoving(self):
        return self.currentSpeedX or self.currentSpeedY

    def isInDrive(self):
        return self.gas >= 0

    def isInReverse(self):
        return self.gas <= 0

    def update(self):
        self.currentSpeedX = self.gas * self.game.horizontalMovement[self.id]
        self.currentSpeedY = self.gas * self.game.verticalMovement[self.id]

        potentialPositionX = self.position[0] + self.currentSpeedX
        potentialPositionY = self.position[1] + self.currentSpeedY

        self.position[0] = min(max(0, potentialPositionX), CONTAINER_WIDTH - self.size[0])
        self.position[1] = min(max(0, potentialPositionY), CONTAINER_HEIGHT - self.size[1])




class TrailerEntity(PhysicsEntity):
    def __init__(self, game, id, entityType, position, size, carEntity, velocity=[0, 0], imgPath=None, convert=True, colorKey=(0, 0, 0)):
        super().__init__(game, id, entityType, position, size, velocity, imgPath, convert, colorKey)
        self.carEntity = carEntity
        self.angle = carEntity.angle
        self.hitchGap = 1


    def update(self):
        ## Used Claude to help with this code
        self.angle = self.carEntity.angle

        # Car center (position is the top-left of the unrotated image)
        carRect = self.carEntity.img.get_rect(topleft=self.carEntity.position)
        carCenter = pg.math.Vector2(carRect.center)

        # Heading on screen. pygame rotates counter-clockwise and y points down,
        direction = self.game.allAngles[self.angle]
        forward = pg.math.Vector2(direction[0], direction[1])

        # Distance between the two centers: half of each body plus a hitch gap
        distance = (self.carEntity.size[0] / 2) + (self.size[0] / 2) + self.hitchGap  # final part is a hitch gap

        trailerCenter = carCenter - forward * distance

        # Store as top-left of the unrotated image, which is what render() expects
        imgRect = self.img.get_rect(center=trailerCenter)
        self.position[0] = imgRect.x
        self.position[1] = imgRect.y

  
    def render(self, destinationSurface):
        ## This code is taken and adapted from https://stackoverflow.com/a/54714144
        currentImage = self.img
        if 90 < self.angle and self.angle < 270:
            currentImage = pg.transform.flip(currentImage, flip_x=False, flip_y=True)
        rotatedImage = pg.transform.rotate(currentImage, self.angle)
        new_rect = rotatedImage.get_rect(center = currentImage.get_rect(topleft = self.position).center)

        destinationSurface.blit(rotatedImage, new_rect.topleft)
        # pg.draw.rect(destinationSurface, (255, 0, 0), new_rect, 2)
