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
        self.rect = pg.Rect(position[0], position[1], size[0], size[1])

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

        self.rect.x = self.position[0] = self.position[0] + self.currentSpeedX
        self.rect.y = self.position[1] = self.position[1] + self.currentSpeedY

class TrailerEntity(PhysicsEntity):
    def __init__(self, game, id, entityType, position, size, carEntity, velocity=[0, 0], imgPath=None, convert=True, colorKey=(0, 0, 0)):
        super().__init__(game, id, entityType, position, size, velocity, imgPath, convert, colorKey)
        self.carEntity = carEntity
        self.hitchGap = 1
        self.maxHitchAngle = 60  # degrees the trailer may fold relative to the car (stops it folding through the car)

        # Distance from the trailer's center to the hitch point
        self.drawbar = self.size[0] / 2 + self.hitchGap

        # The trailer now has its OWN heading (unit vector), starting out lined up with the car
        self.forward = self.getCarForward()
        self.angle = self.vectorToAngle(self.forward)
        self.lastHitch = self.getHitchPoint()


    def reset(self):
        self.forward = self.getCarForward()
        self.angle = self.vectorToAngle(self.forward)
        self.lastHitch = self.getHitchPoint()

    def getCarForward(self):
        direction = self.game.allAngles[self.carEntity.angle]
        return pg.math.Vector2(direction[0], direction[1])


    def getHitchPoint(self):
        # Middle of the car's rear edge
        carCenter = pg.math.Vector2(self.carEntity.position) + pg.math.Vector2(self.carEntity.size) / 2
        return carCenter - self.getCarForward() * (self.carEntity.size[0] / 2)


    def vectorToAngle(self, vector):
        # Inverse of allAngles: pygame rotates counter-clockwise and y points down, hence -y
        return math.degrees(math.atan2(-vector.y, vector.x)) % 360


    def update(self):
        carForward = self.getCarForward()
        hitch = self.getHitchPoint()

        # How far the hitch moved this frame (negative along the car's heading when reversing)
        hitchMove = hitch - self.lastHitch
        self.lastHitch = hitch

        # Only the sideways part of that movement can turn the trailer, because the
        # trailer's wheels stop it sliding sideways
        sideways = pg.math.Vector2(-self.forward.y, self.forward.x)
        lateral = hitchMove.dot(sideways)

        # Swing the trailer's heading toward where the hitch was pulled/pushed
        newForward = self.forward * self.drawbar + sideways * lateral
        self.forward = newForward.normalize()

        # Don't let the trailer fold further than maxHitchAngle relative to the car
        relative = (carForward.angle_to(self.forward) + 180) % 360 - 180
        if abs(relative) > self.maxHitchAngle:
            clamped = max(-self.maxHitchAngle, min(self.maxHitchAngle, relative))
            self.forward = carForward.rotate(clamped)

        # Trailer center sits one drawbar length behind the hitch, along ITS OWN heading
        trailerCenter = hitch - self.forward * self.drawbar
        topLeft = trailerCenter - pg.math.Vector2(self.size) / 2

        self.angle = self.vectorToAngle(self.forward)
        self.rect.x = self.position[0] = topLeft.x
        self.rect.y = self.position[1] = topLeft.y


    def render(self, destinationSurface):
        ## This code is taken and adapted from https://stackoverflow.com/a/54714144
        currentImage = self.img
        if 90 < self.angle and self.angle < 270:
            currentImage = pg.transform.flip(currentImage, flip_x=False, flip_y=True)
        rotatedImage = pg.transform.rotate(currentImage, self.angle)
        new_rect = rotatedImage.get_rect(center = currentImage.get_rect(topleft = self.position).center)

        destinationSurface.blit(rotatedImage, new_rect.topleft)
        pg.draw.rect(destinationSurface, (153, 0, 0), new_rect, 2)