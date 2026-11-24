from scripts.utils import loadImage
from scripts.header import *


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


