# FAA departure delay notices

Check whether the FAA lists a departure delay at Charlotte Douglas or Boston Logan and read the report time.

Use only the airport code and delay direction. The service reads public FAA reports and filters locally. Leave passenger and booking details out.

## Try two examples

Use a terminal with curl. Direct read-only HTTPS is free. No wallet or key is required. A routed request through Telegraph on Sepolia has a registered minimum of 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/travel-disruption
curl -sS -i -H 'Content-Type: application/json' --data '{"route_or_flight":"FAA CLT departure delays"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"route_or_flight":"FAA BOS departure delays"}' "$url"
```

The first and third calls should return HTTP 200. The empty request between them should return HTTP 422. Read disrupted and report_time. A false result means the airport has no matching departure delay listed. Confirm individual flights with the airline.

## Verify the result

[FAA airport status](https://nasstatus.faa.gov/api/airport-status-information) and [airport events](https://nasstatus.faa.gov/api/airport-events), provided by the FAA Air Traffic Control System Command Center. Compare the departure category at the same airport and report time.

The miner requires agreement between two FAA feeds for the airport and direction and rejects reports older than five minutes. An airport delay notice does not establish the status of an individual flight.

On December 30, 2026 both lookups showed no listed departure delays at CLT or BOS in the 21:57:49 UTC FAA report. Both official FAA feeds still showed neither airport under departure delays in a separate check of the 22:01:25 UTC report.

## Recover from an error

For HTTP 422, check the request fields. Restore the airport and delay direction. If the reports disagree, wait for the next update. For HTTP 503, wait and retry. Leave the result unknown until the request succeeds.

[Telegraph miner #6511](https://devnode.telegraphprotocol.com/api/miners/6511) · [Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-travel-disruption-v2.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/TRAVEL_DISRUPTION_GENERAL)
