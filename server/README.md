# The online game list

`list_server.py` keeps the list of open games that Stellar Divide shows on its first screen. It is one file and needs
only Python 3.9 or newer. It doesn't run matches: players still connect straight to the host.

## Putting it online

1. Run `python list_server.py` on any machine or hosting service that is always on. It listens on port 8080, or on the
   one in the environment variable `PORT`.
2. If a hosting service or web server passes requests on to it (most do, and they add https), set `BEHIND_PROXY=1`.
   Without it every player seems to have the proxy's address and nobody can be joined. Don't set it when players reach
   the server directly, or they could list games under someone else's address.
3. Run a single copy. The list is kept in memory, so two copies would show different games.
4. The address has to be reached over IPv4, because that is how players connect to each other.
5. In `project.godot`, set the address without `/games`, then give everyone that version:

   ```ini
   [network]

   list_server="https://games.example.com"
   ```

Without an address the game sends nothing and only shows games on the same network.

To see that it works, open `https://games.example.com/games`. It answers `{"games": []}` when nobody is playing.

## What it knows

A game appears when its host presses "Invite over the internet" and the router agrees, or presses "List it anyway".
Everyone can then see the host's player name and internet address, which is needed to join. The game disappears when the
host leaves, or a minute after a crash. Nothing is written to disk.

## Trying it on one PC

Start it with `ALLOW_PRIVATE=1`, which also lists addresses that only work at home, and use
`list_server="http://127.0.0.1:8080"`.

Tests: `python -m unittest discover server`
