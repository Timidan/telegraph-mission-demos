# Look up an exoplanet measurement

Get a cited answer to a question about one named planet, including units and available uncertainty.

[Telegraph miner #7193](https://sepolia.etherscan.io/tx/0xd963319ef60766cc84d0dc403066ed669ee428266e763ea05980655547ef5942) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/RESEARCH_QUERY_GENERAL) · [Manifest](miner.yaml) · [Recorded requests](demo.json)

## Follow the example

Read the orbital period of TRAPPIST-1 e in days. The source URL contains the exact query. Check the planet name, period, error columns and cited paper against the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html). The second response reports a radius in Earth radii.

```json
{
  "question": "How long does TRAPPIST-1 e take to orbit its star? Cite your source."
}
```

The HTTPS request returned HTTP 200 in 1.797 seconds. The registered label is `brief`.

```json
{
  "answer": "The default Planetary Systems solution in the NASA Exoplanet Archive [1] gives TRAPPIST-1 e a value of 6.101013 days for its orbital period. The archive credits Agol et al. 2021. The reported upper and lower errors are +3.5e-05 and -3.5e-05 days.",
  "source_count": 1,
  "sources": [
    "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+pl_name%2Cpl_orbper%2Cpl_orbpererr1%2Cpl_orbpererr2%2Cpl_orbperlim%2Cpl_refname+from+ps+where+default_flag%3D1+and+lower%28pl_name%29%3D%27trappist-1+e%27&format=json"
  ],
  "brief": "TRAPPIST-1 e has a reported orbital period of 6.101013 days."
}
```

## Try another planet

For an orbital period, change only the catalog name in this request. Put the unit after the planet name. If “in days” precedes the name, HTTP 422 can result. Move it to the end and retry. NASA receives the planet designation and the requested measurement.

```json
{"question":"What is the orbital period of Kepler-186 f in days?"}
```

Replace the contents of `example.json` in your working copy or save the new request as `lookup.json` and use `@lookup.json` in the command below. The December 30 lookup returned 129.9441 days for Kepler-186 f. Check the reported errors and reference in the answer before reusing it. On HTTP 503, wait and retry.

## Replay the requests

From this directory, start the local service with Python 3.11 or later. Live data requires outbound HTTPS.

```sh
python3 -B serve.py 8702
```

In a second terminal in this directory, send the example and an empty request.

```sh
url=http://127.0.0.1:8702/research-query
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

Use `https://sanctions.eval.timidan.xyz/s2p2/miners/research-query` as the URL for the hosted endpoint. The empty request and the unsupported case in [demo.json](demo.json) both returned HTTP 422. The five direct checks ran on December 26, 2026 with three successful responses and two expected refusals. Direct requests bypass Telegraph billing. The minimum network price is 0.01 test USDC.

## Scope and reuse

One default Planetary Systems solution is used per answer. The service handles orbital period, radius, eccentricity, semi-major axis and equilibrium temperature. A new default publication can change the answer. Broad research topics are outside this scope.

The solver and replay server are available for inspection and reproduction. The author retains rights to the code. Source material remains subject to its provider’s terms.
