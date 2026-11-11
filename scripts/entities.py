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
    def __init__(self, game, id, entityType, position, size=None, velocity=[0, 0], imgPath=None, convert=True, colorKey=(0, 0, 0)):
        PhysicsEntity.__init__(self, game, id, entityType, position, size, velocity, imgPath, convert, colorKey)
        self.gas = 0

    def throttle(self):
        self.gas = min(5, self.gas + 0.05)

    def brake(self):
        self.gas = max(0, self.gas - 0.08)

    def coast(self):
        self.gas = max(0, self.gas - 0.03)

    def setDirection(self, direction):
        self.game.horizontalMovement[self.id], self.game.verticalMovement[self.id] = direction

    def update(self):
        potentialPositionX = self.position[0] + self.gas * self.game.horizontalMovement[self.id]
        potentialPositionY = self.position[1] + self.gas * self.game.verticalMovement[self.id]

        self.position[0] = min(max(0, potentialPositionX), CONTAINER_WIDTH - self.size[0])
        self.position[1] = min(max(0, potentialPositionY), CONTAINER_HEIGHT - self.size[1])


