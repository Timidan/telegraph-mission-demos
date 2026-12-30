# DNS response status

[Telegraph miner #7025](https://devnode.telegraphprotocol.com/api/miners/7025) returns a single Boolean, `lookup_ok`. True means DNS status 0, also called NOERROR. The answer list can be empty. This flag alone cannot establish record presence, email delivery or service health.

## Read the examples

Use curl with these reserved examples only. Google Public DNS receives the domain and query type. Direct HTTPS is free and needs no wallet. The registered minimum for Sepolia routing is 0.01 test USDC. Keep personal information and message content out of the requests.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/email-security
curl -sS -i -H 'Content-Type: application/json' --data '{"domain":"example.org","record_type":"MX"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"domain":"example.com","record_type":"MX"}' "$url"
```

Expect HTTP 200, 422, 200. Both saved MX examples returned lookup_ok true. The empty request lacks both fields. Restore them as shown in the last example. On 503, retry later.

## Interpret the result

| Response | Interpretation |
|---|---|
| HTTP 200 and `true` | The resolver returned NOERROR. |
| HTTP 200 and `false` | The resolver returned a status from 1 through 5. |
| HTTP 422 | Check that both fields are present and use MX or TXT. |
| HTTP 503 | No usable resolver response. Leave the result unknown. |

On December 22, 2026 the registered endpoint returned HTTP 200 for both example.org MX with lookup_ok true and example.invalid TXT with lookup_ok false.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-email-security.yaml) · [Field definition](https://devnode.telegraphprotocol.com/engine/v1/intents/EMAIL_SECURITY_GENERAL)
