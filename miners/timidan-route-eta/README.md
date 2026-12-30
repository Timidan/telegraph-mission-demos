# Driving time between public landmarks

Estimate road travel time in seconds for two public coordinates using OSRM’s driving profile.

Use only public landmarks. The service sends both coordinate pairs to the public routing server. Leave private locations out.

## Try two examples

Use a terminal with curl. Direct read-only HTTPS is free. No wallet or key is required. A routed request through Telegraph on Sepolia has a registered minimum of 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/route-eta
curl -sS -i -H 'Content-Type: application/json' --data '{"origin":"51.50735,-0.12776","destination":"51.50332,-0.11954"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"origin":"48.85837,2.29448","destination":"48.86061,2.33764"}' "$url"
```

The first and third calls should return HTTP 200. The empty request between them should return HTTP 422. Enter latitude before longitude. Read duration in seconds. On December 30, 2026 the route estimates were 321 seconds in London and 634 in Paris. The estimates exclude live traffic.

## Verify the result

[OSRM driving profile](https://routing.openstreetmap.de/) using [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Compare the first route’s duration and check where each point snapped to the road network. Road data can change.

The service puts the coordinates in longitude,latitude order for OSRM, requires one route with two waypoints within 1 km of the requested locations and rounds duration to the nearest second.

The public OSRM driving service returned one route per coordinate pair. London took 321 seconds and Paris 634.2 seconds before rounding. The four points snapped to roads between 19 and 140 metres away to the nearest metre.

## Recover from an error

For HTTP 422, check the request fields. Restore both coordinates in latitude,longitude order. The points must differ. For an inaccessible point, try a nearby public road entrance. For HTTP 503, wait and retry. Leave the result unknown until the request succeeds.

[Telegraph miner #6553](https://devnode.telegraphprotocol.com/api/miners/6553) · [Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-route-eta-v8.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/ROUTE_ETA_GENERAL)
