# Support ticket outcomes

Check whether a customer’s issue stayed fixed or came back. See who took each recorded step and which references the ticket cites.

[Telegraph miner #7189](https://sepolia.etherscan.io/tx/0x3210d53aa172b8389d9fe99f7aaf7656860fd31f0a55a0959c950cfa831ab3b8) serves `CUSTOMER_TICKET_RESOLUTION_GENERAL`. The [manifest](miner.yaml) selects `brief` for scoring.

## Follow the recorded example

The hosted request started on December 26, 2026 at 03:52:41 UTC. To inspect the [full recording](demo.json) offline, run `python3 -m json.tool demo.json`.

```json
{
  "ticket": "I cleared cache and cookies for medusa. This cleared out the dead shows. Deleting a show works now."
}
```

The hosted miner returned HTTP 200 in 0.457 seconds. The recorded result includes these fields.

```json
{
  "resolved": true,
  "brief": "It worked after the reporter cleared cache and cookies for medusa."
}
```

The reporter cleared cached browser data and confirmed that deleting a show worked again. In a second ticket, restarting the spooler helped only briefly. The error returned, so the miner kept the ticket open and retained KB-104 in the history. The second request took 0.431 seconds.

## Reproduce the result

Use Python 3.11 or later with its standard library. The local service works offline. Start the loopback service in this directory.

```sh
python3 -B serve.py 8702
```

From a second terminal in this directory, send the [example](example.json) and then an empty request.

```sh
url=http://127.0.0.1:8702/customer-ticket-resolution
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

Compare resolved, brief and the order of steps with demo.json. The empty request returned HTTP 422 in 0.436 seconds.

```json
{
  "error": "Supply the documented, nonempty string parameters."
}
```

To repeat the direct hosted checks, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/customer-ticket-resolution` and repeat both calls. Stop the local server with Ctrl+C.

## Evidence and limits

A separate cable-replacement example credited the agent with the repair. A closed status without evidence of a fix returned HTTP 422. Redact personal information and use one chronological English ticket. An explicit resolution takes precedence over the last reported action. Temporal order alone cannot establish the cause of a recovery. The miner extracts stated facts and declines conflicting outcomes.

The [Sepolia registration](https://sepolia.etherscan.io/tx/0x3210d53aa172b8389d9fe99f7aaf7656860fd31f0a55a0959c950cfa831ab3b8) was included at block 12413988. The registered service minimum is 0.01 test USDC per request. Direct HTTPS checks bypass Telegraph billing.

## Sources and reuse

[Medusa issue 9553](https://github.com/pymedusa/Medusa/issues/9553), reporter’s June 27, 2021 follow-up, first three sentences.

The [solver](CUSTOMER_TICKET_RESOLUTION_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

[Hosted manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-customer-ticket-resolution.yaml) · SHA-256 `d1b529d83fc4a100bfd4d8de98bd7a24d2645cb661bef7870ee9412976b7a67c`
