# Hourly forecast highs and lows

Compare forecast temperature ranges for two cities over a chosen number of hours starting at the current UTC hour. [Telegraph miner #6702](https://devnode.telegraphprotocol.com/api/miners/6702) returns `temp_max_c` for this check.

## Run the check

Open a terminal with curl. These read-only HTTPS requests are free and need no wallet. Use public city names and a whole number of hours from 1 through 240. The registered minimum for a request routed through Telegraph on Sepolia is 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/weather-forecast
curl -sS -i -H 'Content-Type: application/json' --data '{"location":"Lagos, Nigeria","window_hours":"24"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"location":"Nairobi, Kenya","window_hours":"12"}' "$url"
```

Expect 200, 422, 200. Read temp_max_c, temp_min_c and when. The final timestamp is exclusive. Forecasts change as new model runs arrive. On HTTP 503, retry later.

## Check the source

Use [Open-Meteo hourly forecasts](https://open-meteo.com/en/docs) in UTC. Lagos uses 6.45, 3.39 and Nairobi uses −1.29, 36.82. The service sends those city coordinates, the hourly measures and the requested length. Take the maximum and minimum of the hourly temperature_2m readings in Celsius. The precipitation figure is the highest hourly probability in the window. For a new comparison, fetch both records in the same UTC hour.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-weather-forecast.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/WEATHER_FORECAST_GENERAL)
