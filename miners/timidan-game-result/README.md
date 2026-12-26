# Resolve a completed fixture by competition and date

Verify a score by team, date and competition, keeping home and away totals separate from the winner.

[Telegraph miner #6651](https://devnode.telegraphprotocol.com/api/miners/6651) serves `GAME_RESULT_GENERAL`. The [registered manifest](miner.yaml) selects `home_score` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:38 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "game": "Philadelphia Eagles vs Kansas City Chiefs, Super Bowl LVII, 2023-02-12"
}
```

The miner returned HTTP 200 in 0.704 seconds.

```json
{
  "home_team": "Philadelphia Eagles",
  "away_team": "Kansas City Chiefs",
  "home_score": 35,
  "away_score": 38,
  "date": "2023-02-12",
  "winner": "Kansas City Chiefs"
}
```

Kansas City won Super Bowl LVII 38–35. Philadelphia was the designated home side, so `home_score` is 35. The Boston–Dallas example returns Boston 106, Dallas 88. The earlier refusal changes the Super Bowl number while keeping the date and teams.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/game-result
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.437 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/game-result` and repeat the two calls.

## Evidence and limits

The initial comparison matched 15 of 16 fixtures against separately collected results. After a date-format correction the replay matched all 16. Four additional fixtures matched in either team order. Scores exclude shootout tallies, which can still determine the winner.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.704 and 1.450 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

These examples use [ESPN scoreboards](https://www.espn.com/nfl/scoreboard/_/dates/20230212) for published results. The solver also accepts a clearly labeled completed recap or supported NHL fixture. Live games and uncertain matches are outside scope. Install system time zone data for named-zone lookups.

The [solver](GAME_RESULT_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `b7355dbb29a0457e861f943b2fcf9426ca42f649c56926b6c8388a206a8ae8ee`
