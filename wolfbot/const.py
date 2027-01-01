from __future__ import annotations

import argparse
import logging
import random
import sys
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING, cast

from wolfbot.enums import Role, Solver
from wolfbot.log import logger

if TYPE_CHECKING:
    from types import ModuleType


def init_program(is_tests: bool) -> argparse.Namespace:
    """Command Line Arguments"""
    parser = argparse.ArgumentParser(description="config constants for main.py")
    # fmt: off
    parser.add_argument("--num_games", "-n", type=int, default=1,
                        help="specify number of games")
    parser.add_argument("--log_level", "-l", type=str,
                        choices=("trace", "debug", "info", "warn"),
                        help="set logging level")
    parser.add_argument("--replay", "-r", action="store_true",
                        help="replay previous game")
    parser.add_argument("--seed", "-s",
                        help="specify game seed")
    parser.add_argument("--user", "-u", action="store_true",
                        help="enable interactive mode")
    # fmt: on
    return parser.parse_args("" if is_tests else sys.argv[1:])


ARGS = init_program("pytest" in sys.modules)
if ARGS.seed:
    random.seed(ARGS.seed)

# Game Constants
# These are the player roles used in a game.
ROLES: tuple[Role, ...] = (
    Role.DOPPELGANGER,
    Role.DRUNK,
    Role.INSOMNIAC,
    Role.HUNTER,
    Role.MASON,
    Role.MASON,
    Role.MINION,
    Role.ROBBER,
    Role.SEER,
    Role.TANNER,
    Role.TROUBLEMAKER,
    Role.WOLF,
    Role.WOLF,
    Role.VILLAGER,
    Role.VILLAGER,
    Role.VILLAGER,
)
NUM_ROLES = cast(int, len(ROLES))
NUM_CENTER: int = 3 if NUM_ROLES > 8 else 0
# Randomize or use literally the order of the ROLES constant above.
RANDOMIZE_ROLES: bool = True
# Enable multi-statement rounds.
MULTI_STATEMENT: bool = False

""" Simulation Constants """
NUM_GAMES = ARGS.num_games
MAX_LOG_GAMES = 10
FIXED_WOLF_INDEX: int = -1
SAVE_REPLAY = NUM_GAMES < MAX_LOG_GAMES
REPLAY_STATE = Path("data/replay_state.json")
REPLAY = ARGS.replay

""" Util Constants """
ROLE_SET: frozenset[Role] = frozenset(ROLES)
SORTED_ROLE_SET = sorted(ROLE_SET)
ROLE_COUNTS = Counter(ROLES)  # Dict of {Role.VILLAGER: 3, Role.WOLF: 2, ... }
NUM_PLAYERS: int = NUM_ROLES - NUM_CENTER

""" Game Rules """
AWAKE_ORDER = (
    Role.DOPPELGANGER,
    Role.WOLF,
    Role.MINION,
    Role.MASON,
    Role.NONE,  # placeholder for Doppelganger
    Role.SEER,
    Role.ROBBER,
    Role.TROUBLEMAKER,
    Role.DRUNK,
    Role.INSOMNIAC,
)
VILLAGE_ROLES = (
    frozenset(
        {
            Role.VILLAGER,
            Role.MASON,
            Role.SEER,
            Role.ROBBER,
            Role.TROUBLEMAKER,
            Role.DRUNK,
            Role.INSOMNIAC,
            Role.HUNTER,
            Role.DOPPELGANGER,
        }
    )
    & ROLE_SET
)
EVIL_ROLES = frozenset({Role.TANNER, Role.WOLF, Role.MINION}) & ROLE_SET

""" Village Players """
CENTER_SEER_PROB: float = 0.9
SMART_VILLAGERS: bool = True
SOLVER: Solver = Solver.NORMAL
MAX_RELAXED_SOLVER_SOLUTIONS: int | None = 5  # len(const.VILLAGE_ROLES)

""" Werewolf Players """
# Basic Wolf Player (Pruned statement set)
USE_REG_WOLF: bool = True
INCLUDE_STATEMENT_RATE = 0.7

# Expectimax Wolf, Minion, Tanner
EXPECTIMAX_WOLF: bool = False
EXPECTIMAX_DEPTH = 1
BRANCH_FACTOR = 5
EXPECTIMAX_TANNER: bool = False
EXPECTIMAX_MINION = EXPECTIMAX_WOLF

# Reinforcement Learning Wolf
RL_WOLF = False
EXPERIENCE_PATH = Path("wolfbot/learning/simulations/wolf.json")

""" Interactive Game Constants """
INTERACTIVE_MODE = ARGS.user
IS_USER = [False] * NUM_ROLES
USER_ROLE: Role = Role.NONE
NUM_OPTIONS = 5
INFLUENCE_PROB = 0.1

""" Logging """
if ARGS.log_level:
    log_levels = {
        "trace": logger.trace_level,
        "debug": logging.DEBUG,
        "info": logging.INFO,
        "warn": logging.WARNING,
    }
    logger.set_level(log_levels[ARGS.log_level])
elif INTERACTIVE_MODE:
    logger.set_level(logging.INFO)


def verify_valid_const_config(const: ModuleType) -> None:
    if const.USER_ROLE is not Role.NONE and const.USER_ROLE not in const.ROLE_SET:
        raise RuntimeError(f"USER_ROLE is invalid: {const.USER_ROLE}")
    if const.EXPECTIMAX_WOLF and const.RL_WOLF:
        raise RuntimeError("EXPECTIMAX_WOLF and RL_WOLF cannot both be enabled.")
    if Role.DRUNK in const.ROLE_SET and const.NUM_CENTER <= 0:
        raise RuntimeError("Drunk cannot be included when there are no center cards.")
    if Role.MASON in const.ROLE_SET and const.ROLE_COUNTS[Role.MASON] != 2:
        raise RuntimeError("Exactly 2 Masons must be included to play.")
    if const.NUM_PLAYERS <= 1 and (
        Role.ROBBER in const.ROLE_SET or Role.SEER in const.ROLE_SET
    ):
        raise RuntimeError("There are too few players to include Robber and Seer.")
    if const.NUM_PLAYERS <= 2 and Role.TROUBLEMAKER in const.ROLE_SET:
        raise RuntimeError("There are too few players to include Troublemaker.")
