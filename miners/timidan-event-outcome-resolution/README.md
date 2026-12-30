# Football outcome resolution

Resolve a yes-or-no football question from a completed match, including the effect of a penalty shootout on the winner.

[Telegraph miner #6503](https://devnode.telegraphprotocol.com/api/miners/6503) serves `EVENT_OUTCOME_RESOLUTION_GENERAL`. The [registered manifest](miner.yaml) labels the response with `outcome`. The [intent](https://devnode.telegraphprotocol.com/engine/v1/intents/EVENT_OUTCOME_RESOLUTION_GENERAL) scores the matching boolean `resolved_yes`.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:30:57 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "event": "Did France win the 2022 World Cup final?"
}
```

The miner returned HTTP 200 in 0.447 seconds.

```json
{
  "event": "Did France win the 2022 World Cup final?",
  "outcome": "no",
  "resolved_yes": false,
  "resolved_at": "2022-12-18",
  "sources": [
    "https://raw.githubusercontent.com/openfootball/worldcup.json/master/2022/worldcup.json"
  ],
  "competition": "World Cup 2022",
  "teams": [
    "Argentina",
    "France"
  ],
  "scores": {
    "regulation": [
      2,
      2
    ],
    "after_extra_time": [
      3,
      3
    ],
    "shootout": [
      4,
      2
    ]
  },
  "attribution": "OpenFootball, CC0 1.0",
  "basis": "Completed match including any extra time and shootout.",
  "winner": "Argentina"
}
```

France and Argentina finished extra time level at 3–3. Argentina won the shootout 4–2. The miner answered no for a French win and yes for an Argentine win.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/event-outcome-resolution
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.459 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/event-outcome-resolution` and repeat the two calls.

## Evidence and limits

Two more questions correctly distinguished a draw from an Arsenal win in the March 31, 2024 match at Manchester City. The miner declined an unsupported 2021 World Cup final. Questions must identify a unique archived fixture.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.447 and 0.417 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The [OpenFootball archive](https://github.com/openfootball/worldcup.json) supplies results under CC0 1.0. Compare the shootout against [FIFA’s match report](https://www.fifa.com/en/tournaments/mens/worldcup/qatar2022/articles/france-argentina-lionel-messi-kylian-mbappe-fifa-world-cup-qatar-2022) and the draw with the [Premier League match report](https://www.premierleague.com/en/news/3943544). A match result by itself does not establish a market payout.

The [solver](EVENT_OUTCOME_RESOLUTION_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `5ee881fe066b060fa3bbdbe59f08e4538181a4e50101875ec0883c0d9eb9b5df`
