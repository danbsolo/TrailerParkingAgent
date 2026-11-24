import torch
import random
from main import Game, N_ACTIONS

env = Game(headless=False)
state = env.reset()
total = 0
for step in range(5000):
    state, reward, done, parked = env.step(random.randrange(N_ACTIONS))
    total += reward
    env.render()
    if done:
        print("episode reward:", round(total, 1))
        total = 0
        state = env.reset()