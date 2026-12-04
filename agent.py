import numpy as np
import pygame as pg
import torch
import torch.nn as nn
from torch.distributions import Categorical
from main import Game, N_ACTIONS, OBS_DIM
torch.set_num_threads(1)
torch.distributions.Distribution.set_default_validate_args(False)
import matplotlib.pyplot as plt


STEPS_PER_UPDATE = 2048
UPDATES = 2000
EPOCHS = 10
GAMMA = 0.99
CLIP = 0.2
LR = 3e-4


def to_tensor(x):
    return torch.tensor(x, dtype=torch.float32)


def make_agent():
    policy = nn.Sequential(
        nn.Linear(OBS_DIM, 64),
        nn.Tanh(),
        nn.Linear(64, N_ACTIONS),
    )
    value = nn.Sequential(
        nn.Linear(OBS_DIM, 64),
        nn.Tanh(),
        nn.Linear(64, 1),
    )
    params = list(policy.parameters()) + list(value.parameters())
    optimizer = torch.optim.Adam(params, lr=LR)
    return policy, value, optimizer

def act(policy, obs):
    with torch.no_grad():
        logits = policy(to_tensor(obs))
        dist = Categorical(logits=logits)
        action = dist.sample()
        log_prob = dist.log_prob(action)
    return action.item(), log_prob.item()


def collect(env, policy, obs):
    all_obs = []
    actions = []
    log_probs = []
    rewards = []
    dones = []
    parked_count = 0

    for step in range(STEPS_PER_UPDATE):
        action, log_prob = act(policy, obs)
        next_obs, reward, done, parked = env.step(action)

        all_obs.append(obs)
        actions.append(action)
        log_probs.append(log_prob)
        rewards.append(reward)
        dones.append(done)

        if parked:
            parked_count += 1
        if done:
            obs = env.reset()
        else:
            obs = next_obs

    return all_obs, actions, log_probs, rewards, dones, parked_count, obs


def compute_returns(rewards, dones, last_value):
    returns = []
    running = last_value

    # walk backwards through the steps
    for i in range(len(rewards) - 1, -1, -1):
        if dones[i]:
            running = 0.0
        running = rewards[i] + GAMMA * running
        returns.append(running)

    returns.reverse()
    return to_tensor(returns)


def update(policy, value, optimizer, all_obs, actions, old_log_probs, returns):
    obs = to_tensor(np.array(all_obs))
    actions = torch.tensor(actions)
    old_log_probs = torch.tensor(old_log_probs)

    # how much better each action was than expected
    with torch.no_grad():
        values = value(obs).squeeze(-1)
        advantages = returns - values
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

    for epoch in range(EPOCHS):
        dist = Categorical(logits=policy(obs))
        new_log_probs = dist.log_prob(actions)
        ratio = torch.exp(new_log_probs - old_log_probs)

        # PPO clipped policy loss
        normal = ratio * advantages
        clipped = torch.clamp(ratio, 1 - CLIP, 1 + CLIP) * advantages
        policy_loss = -torch.min(normal, clipped).mean()

        # value loss
        values = value(obs).squeeze(-1)
        value_loss = ((values - returns) ** 2).mean()

        # We need entropy since finding how to park the first time is hard so if not the agent will get stuck and never explore other options aka parking
        entropy = dist.entropy().mean()

        loss = policy_loss + 0.5 * value_loss - 0.01 * entropy

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()


def train():
    env = Game(headless=True)
    policy, value, optimizer = make_agent()
    obs = env.reset()
    reward_history = [] #for plotting the progress
    for i in range(UPDATES):
        all_obs, actions, log_probs, rewards, dones, parked_count, obs = collect(env, policy, obs)

        with torch.no_grad():
            last_value = value(to_tensor(obs)).item()

        returns = compute_returns(rewards, dones, last_value)
        update(policy, value, optimizer, all_obs, actions, log_probs, returns)

        episodes = sum(dones)
        if episodes == 0:
            episodes = 1

        avg_reward = round(sum(rewards) / episodes, 1)
        reward_history.append(avg_reward)
        print("Update: ", i, " avg reward:", avg_reward, " parked:", parked_count, "/", episodes)

    # Plot the training progress
    plt.plot(reward_history)
    plt.xlabel("Update")
    plt.ylabel("Average Reward")
    plt.title("Training Progress")
    plt.savefig("policyPlot.png")
    plt.show()

    return policy

#watch back a trained agent play the game
def watch(policy):
    env = Game(headless=False)
    obs = env.reset()

    for step in range(5000):
        pg.event.pump()
        action, log_prob = act(policy, obs)
        obs, reward, done, parked = env.step(action)
        env.render()

        if done:
            obs = env.reset()


if __name__ == "__main__":
    policy = train()
    torch.save(policy.state_dict(), "policy.pt")
    watch(policy)