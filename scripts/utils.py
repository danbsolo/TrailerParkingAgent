import pygame as pg
import os

BASE_IMG_PATH = os.path.join("data", "images")

def loadImage(path, convert=True, colorKey=(0, 0, 0), size=None):
    img = pg.image.load(os.path.join(BASE_IMG_PATH, path))

    # convert() makes image more efficient for rendering
    if convert:
        img = img.convert()

    if colorKey:
        img.set_colorkey((0, 0, 0))

    if size:
        img = pg.transform.scale(img, size)

    return img
