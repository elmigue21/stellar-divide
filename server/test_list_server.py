"""python -m unittest discover server"""
import json
import threading
import unittest
import urllib.error
import urllib.request

import list_server
from list_server import Games, make_server

GAME = {"token": "a" * 32, "id": 5, "name": "Ana", "port": 7777, "players": 2, "version": "0.2.0", "started": False}


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


class GamesTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.games = Games(self.clock)

    def put(self, ip="8.8.8.8", **changes):
        return self.games.put(ip, {**GAME, **changes})

    def test_lists_a_game_without_its_token(self):
        self.assertEqual(self.put(), "")
        self.assertEqual(self.games.list(), [{"ip": "8.8.8.8", "id": 5, "name": "Ana", "port": 7777, "players": 2, "version": "0.2.0", "started": False}])

    def test_a_game_that_goes_quiet_disappears(self):
        self.put()
        self.clock.now += list_server.KEEP_SECONDS - 1
        self.assertEqual(len(self.games.list()), 1)
        self.put(players=3)
        self.clock.now += list_server.KEEP_SECONDS - 1
        self.assertEqual(self.games.list()[0]["players"], 3)
        self.clock.now += 2
        self.assertEqual(self.games.list(), [])

    def test_only_its_host_can_close_it(self):
        self.put()
        self.games.close("8.8.8.8", "b" * 32)
        self.games.close("9.9.9.9", GAME["token"])
        self.assertEqual(len(self.games.list()), 1)
        self.games.close("8.8.8.8", GAME["token"])
        self.assertEqual(self.games.list(), [])

    def test_refuses_nonsense(self):
        for change in ({"token": "short"}, {"token": 7}, {"id": "x"}, {"id": True}, {"name": ""}, {"name": 3}, {"port": 0}, {"port": 70000},
                       {"players": -1}, {"version": None}, {"started": "no"}):
            self.assertNotEqual(self.put(**change), "", change)
        self.assertNotEqual(self.games.put("8.8.8.8", ["list"]), "")
        self.assertEqual(self.games.list(), [])

    def test_cleans_and_cuts_names(self):
        self.put(name="A\n\u202eB" + "x" * 100)
        self.assertEqual(self.games.list()[0]["name"], ("AB" + "x" * 100)[:24])

    def test_only_addresses_friends_can_reach(self):
        for ip in ("10.0.0.4", "192.168.1.2", "100.64.0.1", "127.0.0.1", "2001:4860:4860::8888", "junk"):
            self.assertNotEqual(self.put(ip), "", ip)

    def test_one_address_cannot_fill_the_list(self):
        for i in range(list_server.MOST_PER_ADDRESS):
            self.assertEqual(self.put(token=str(i) * 32), "")
        self.assertNotEqual(self.put(token="z" * 32), "")
        self.assertEqual(self.put("9.9.9.9"), "")

    def test_slows_down_whoever_asks_too_often(self):
        self.assertTrue(all(self.games.may_ask("1.1.1.1") for _ in range(list_server.MOST_ASKS)))
        self.assertFalse(self.games.may_ask("1.1.1.1"))
        self.assertTrue(self.games.may_ask("1.1.1.2"))
        self.clock.now += 61
        self.assertTrue(self.games.may_ask("1.1.1.1"))


class ServerTest(unittest.TestCase):
    def start(self, **options):
        server = make_server("127.0.0.1", 0, **options)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = "http://127.0.0.1:%d/games" % server.server_port

    def ask(self, body=None, headers={}, url=None):
        data = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(url or self.url, data, headers), timeout=5) as answer:
                return answer.status, json.loads(answer.read())
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.loads(error.read())

    def test_put_list_close(self):
        self.start(allow_private=True)
        self.assertEqual(self.ask(GAME)[0], 200)
        status, games = self.ask()
        self.assertEqual((status, games["games"][0]["ip"]), (200, "127.0.0.1"))
        self.assertEqual(self.ask({"token": GAME["token"], "closed": True})[0], 200)
        self.assertEqual(self.ask()[1], {"games": []})

    def test_bad_requests(self):
        self.start(allow_private=True)
        self.assertEqual(self.ask(b"{nope")[0], 400)
        self.assertEqual(self.ask(b"[" * 1000)[0], 400)
        self.assertEqual(self.ask(b"x" * 5000)[0], 413)
        self.assertEqual(self.ask(url=self.url + "/other")[0], 404)

    def test_believes_a_proxy_only_when_told_to(self):
        self.start()
        self.assertEqual(self.ask(GAME, {"X-Forwarded-For": "8.8.8.8"})[0], 400)
        self.start(behind_proxy=True)
        self.assertEqual(self.ask(GAME, {"X-Forwarded-For": "6.6.6.6, 8.8.8.8"})[0], 200)
        self.assertEqual(self.ask()[1]["games"][0]["ip"], "8.8.8.8", "the last one is the proxy's own word")


if __name__ == "__main__":
    unittest.main()
