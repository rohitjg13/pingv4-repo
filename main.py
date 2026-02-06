"""
A test runner.

HOW TO USE:
1. Create your bot in submissions/yourname_yournetid.py
2. Change the import line to import YOUR bot
3. Run python main.py
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pingv4 import Connect4Game, MinimaxBot, RandomBot
from submissions.ojasw_ok859 import ok859


def main():
    bot = ok859()
    print("=" * 50)
    print(f"Testing Bot: {bot.strategy_name}")
    print(f"Author: {bot.author_name} ({bot.author_netid})")
    print("=" * 50)
    print()

    # Test 1: Your Bot vs Random Bot
    print("Test 1: ok859 vs Random Bot")
    game = Connect4Game(player1=ok859, player2=RandomBot)
    game.run()

    # Test 2: Your Bot vs Minimax Bot
    print("Test 2: ok859 vs Minimax Bot")
    game = Connect4Game(player1=ok859, player2=MinimaxBot)
    game.run()

    # Test 3: Your Bot vs Your Bot
    print("Test 3: ok859 vs ok859")
    game = Connect4Game(player1=ok859, player2=ok859)
    game.run()


if __name__ == "__main__":
    main()
