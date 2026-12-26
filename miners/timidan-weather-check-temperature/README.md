# Check the temperature in a city or at an airport

Ask for a temperature in degrees Celsius using a city and country, a latitude and longitude pair, or a station identifier such as `ICAO: DNMM`.

[Telegraph miner #6557](https://devnode.telegraphprotocol.com/api/miners/6557) handles `WEATHER_CHECK_TEMPERATURE`. The [registered manifest](miner.yaml) maps the answer to `temperature_c`.

## Follow a recorded request

Set `location` to the place name or coordinates. The miner looks for a recent airport report within 10 km of the city or 1 km of explicit coordinates and within 75 m of the local elevation. It checks the station, observation time and temperature against the raw report.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:58 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"location": "Lagos, Nigeria"}
```

The miner returned HTTP 200 in 0.977 seconds. Here is the response.

```json
{
  "temperature_c": 27.4
}
```

The Lagos example returned 27.4 °C. A city lookup can fall back to current model data when no nearby station qualifies. An explicit station request requires an observation from that station. Use coordinates to resolve an ambiguous place name.

Sending an empty object returned HTTP 422 in 0.444 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

## Run a fresh lookup

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

From a second terminal in the same directory, run the [example](example.json) and then the missing-field check.

```sh
url=http://127.0.0.1:8702/weather-check-temperature
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/weather-check-temperature` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 2 of 2 validator questions and passed 2 of 2 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 0.977 to 12.271 seconds, with a median of 3.612 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

[NOAA Aviation Weather Center](https://aviationweather.gov/data/api/) supplies METAR reports. [Open-Meteo](https://open-meteo.com/) supplies current model data and geocoding based on [GeoNames](https://www.geonames.org/). The response contains only the temperature. Conditions can vary within a city. [Open-Meteo attribution and terms](https://open-meteo.com/en/terms)

The [solver](WEATHER_CHECK_TEMPERATURE.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `034efd30225be03e0556344297ce57c376c6b4dbde3ada1cb4ffecc1adf50ee0`
