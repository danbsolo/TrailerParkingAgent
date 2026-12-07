import numpy as np
import pygame as pg
import torch
import torch.nn as nn
from torch.distributions import Categorical
from main import Game, N_ACTIONS, OBS_DIM
torch.set_num_threads(1)
torch.distributions.Distribution.set_default_validate_args(False)
import matplotlib.pyplot as plt
import time

STEPS_PER_UPDATE = 4096
UPDATES = 5000
EPOCHS = 10
GAMMA = 0.99
CLIP = 0.2
LR = 3e-4

N_ENVS = 16 #basically how many games we run at once
STEPS_PER_ENV = STEPS_PER_UPDATE // N_ENVS

def to_tensor(x):
    return torch.tensor(x, dtype=torch.float32)


def make_agent():
    policy = nn.Sequential(
        nn.Linear(OBS_DIM, 128),
        nn.Tanh(),
        nn.Linear(128, 128),
        nn.Tanh(),
        nn.Linear(128, N_ACTIONS),
    )
    value = nn.Sequential(
        nn.Linear(OBS_DIM, 128),
        nn.Tanh(),
        nn.Linear(128, 128),
        nn.Tanh(),
        nn.Linear(128, 1),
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
    return action.numpy(), log_prob.numpy() 


def collect(envs, policy, obs):
    all_obs = []
    actions = []
    log_probs = []
    rewards = []
    dones = []
    parked_count = 0

    for step in range(STEPS_PER_ENV):
        step_actions, step_log_probs = act(policy, obs)
        step_rewards = np.zeros(N_ENVS)
        step_dones = np.zeros(N_ENVS)
        all_obs.append(obs.copy())
        for i, env in enumerate(envs):
            next_obs, reward, done, parked = env.step(step_actions[i])
            step_rewards[i] = reward
            step_dones[i] = done
            if parked:
                parked_count += 1
            if done:
                next_obs = env.reset()   # only THIS car restarts
            obs[i] = next_obs
        actions.append(step_actions)
        log_probs.append(step_log_probs)
        rewards.append(step_rewards)
        dones.append(step_dones)

    return np.array(all_obs), np.array(actions), np.array(log_probs), np.array(rewards), np.array(dones), parked_count, obs


def compute_returns(rewards, dones, last_value):
    T = len(rewards)
    returns = np.zeros_like(rewards)
    running = last_value

    # walk backwards through the steps
    for t in reversed(range(T)):
        running = rewards[t] + GAMMA * running * (1 - dones[t])
        returns[t] = running


    return to_tensor(returns)


def update(policy, value, optimizer, all_obs, actions, old_log_probs, returns):
    all_obs = all_obs.reshape(-1, OBS_DIM)
    actions = actions.reshape(-1)
    old_log_probs = old_log_probs.reshape(-1)
    returns = returns.reshape(-1)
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
    envs = []
    obs = []
    for i in range(N_ENVS):
        env = Game(headless=True)
        envs.append(env)
        obs.append(env.reset())
    obs = np.array(obs)

    policy, value, optimizer = make_agent()
    reward_history = [] #for plotting the progress
    for i in range(UPDATES):
        all_obs, actions, log_probs, rewards, dones, parked_count, obs = collect(envs, policy, obs)

        with torch.no_grad():
            last_value = value(to_tensor(obs)).squeeze(-1).numpy()

        returns = compute_returns(rewards, dones, last_value)
        update(policy, value, optimizer, all_obs, actions, log_probs, returns)

        episodes = dones.sum()
        if episodes == 0:
            episodes = 1

        avg_reward = round(rewards.sum() / episodes, 1)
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
    start = time.perf_counter()
    policy = train()
    end = time.perf_counter()
    print("Training took", round(end - start, 1), "seconds")
    torch.save(policy.state_dict(), "policy.pt")
    watch(policy)