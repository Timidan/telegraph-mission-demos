# MLB home score by fixture date

Look up the home and away scores for two MLB teams on a specific date and check whether the game finished.

Use public team names and a date. The service requests that date’s public MLB schedule and matches the clubs locally.

## Try two examples

Use a terminal with curl. Direct read-only HTTPS is free. No wallet or key is required. A routed request through Telegraph on Sepolia has a registered minimum of 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/sports-score
curl -sS -i -H 'Content-Type: application/json' --data '{"game":"Dodgers at Yankees 2024-10-30"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"game":"Dodgers at Yankees 2024-10-29"}' "$url"
```

The first and third calls should return HTTP 200. The empty request between them should return HTTP 422. Read home_team, home_score, away_score and status. The Yankees scored six on October 30 and eleven on October 29. Both games were final.

## Verify the result

[MLB official schedule for both dates](https://statsapi.mlb.com/api/v1/schedule?sportId=1&startDate=2024-10-29&endDate=2024-10-30&gameTypes=W). Check officialDate, teams.home.score and teams.away.score.

The service matches both clubs and the fixture date against MLB’s official schedule. It requires one game. The team after “at” is the home team. Check status before treating a score as final.

The official MLB schedule confirmed both games. On October 30, 2024 the home Yankees scored 6 and the visiting Dodgers 7. The previous day the Yankees scored 11 and the Dodgers 4. The home score followed the Yankees on both days.

## Recover from an error

For HTTP 422, check the request fields. Restore the visiting club first, the word “at”, the home club and the YYYY-MM-DD date. Check the official schedule if more than one fixture matches. For HTTP 503, wait and retry. Leave the result unknown until the request succeeds.

[Telegraph miner #6655](https://devnode.telegraphprotocol.com/api/miners/6655) · [Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-sports-score.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/SPORTS_SCORE_GENERAL)
