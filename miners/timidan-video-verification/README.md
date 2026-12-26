# NASA animation provenance

Check whether NASA describes a specific video as an animation and lists the exact MP4 rendition in its archive.

[Telegraph miner #6706](https://devnode.telegraphprotocol.com/api/miners/6706) serves `VIDEO_VERIFICATION_GENERAL`. The [registered manifest](miner.yaml) selects `verdict` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:42:08 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "video_url": "https://images-assets.nasa.gov/video/GSFC_20130531_GPM_m11288_Raindrop_Only/GSFC_20130531_GPM_m11288_Raindrop_Only~orig.mp4"
}
```

The miner returned HTTP 200 in 0.988 seconds.

```json
{
  "verdict": "Synthetic",
  "evidence": [
    "https://images.nasa.gov/details/GSFC_20130531_GPM_m11288_Raindrop_Only",
    "https://images-api.nasa.gov/asset/GSFC_20130531_GPM_m11288_Raindrop_Only"
  ],
  "summary": "NASA lists this file as an animation in the title and description. Synthetic here means animated, with no inference about AI."
}
```

The raindrop animation and the NISAR mission reel appeared in NASA’s catalog and file manifests. Each returned Synthetic, meaning the publisher identified an animation.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/video-verification
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.451 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/video-verification` and repeat the two calls.

## Evidence and limits

Changing the requested NISAR filename to an unsupported rendition produced HTTP 422. The check requires the archive entry, title, description and exact asset path. It draws no conclusion about AI generation or later edits.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.988 and 1.015 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

Compare the [raindrop catalog entry](https://images.nasa.gov/details/GSFC_20130531_GPM_m11288_Raindrop_Only) and [NISAR catalog entry](https://images.nasa.gov/details/JPL-20250318-NISARf-0001-NISAR_Animation_Reel) with the asset lists linked in the recording. Only metadata and URLs are included. The solver does not download the video.

The [solver](VIDEO_VERIFICATION_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `c8c2e15e6414baf371bdb94cef0eca85b9546c445e958032defe1c709f33cdbc`
