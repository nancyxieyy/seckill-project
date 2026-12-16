# Seckill load test (2026-12-16)

One run on a single VM. JMeter 5.6.3, plan `seckill-test.jmx`.

## Environment

- 4 vCPU (Intel Xeon, KVM), 15 GiB RAM, Ubuntu 24.04
- Same machine: MySQL 8.0.46, Redis 7.0.15, RabbitMQ 3.12.1, Spring Boot on JDK 21, JMeter 5.6.3
- `spring.jpa.show-sql=true` left on
- `POST /api/seckill/do_seckill` with `{"goodsId":2}`
- Seed stock for goods 2: 10. End date extended to 2030-12-31 by Flyway `V2__Extend_seckill_end_date.sql`, otherwise startup would not load any stock
- 200 threads, ramp 1 second, duration 10 seconds
- 200 JWTs, one pinned to each thread (`loadtest/prepare_tokens.py`)

HTTP 200 is accepted. Response codes 500101 (sold out) and 500102 (repeat purchase) are expected and are not errors. Anything else is an error.

## Measured results

Source: JMeter `statistics.json` for this run (p95 = pct2, p99 = pct3).

| Label | Samples | Error % | Avg ms | p95 ms | p99 ms | JMeter throughput |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| seckill_accepted | 10 | 0 | 90.90 | 119 | 119 | n/a (only 10 samples) |
| seckill_sold_out | 22668 | 0 | 80.01 | 128 | 277 | 2307.65/s |
| seckill_repeat_purchase | 0 | — | — | — | — | — |
| seckill_error | 0 | — | — | — | — | — |
| Total | 22678 | 0 | 80.02 | 128 | 277 | 2308.66/s |

Min / max for the total: 1 ms / 1249 ms. Median 65 ms.

After Redis stock reached 0, the API returns sold out before it checks the per-user set, so this run produced no 500102 samples. A single-user check before the run, while stock was still available, returned HTTP 200 and then HTTP 400 with code 500102.

## Oversell check

Taken after `seckillQueue` had 0 messages.

| Check | Value |
| :--- | :--- |
| goods 2 stock before | 10 |
| `seckill_goods.stock_count` for goods 2 | 0 |
| `seckill_goods.version` for goods 2 | 10 |
| `seckill_order` rows | 10 |
| `order_info` rows for goods 2 | 10 |
| Redis `seckill:stock:2` | 0 |
| Redis `SCARD seckill:users:2` | 10 |
| Redis stock for goods 3 / 4 | 50 / 100 |
| DB stock for goods 3 / 4 | 50 / 100 |

Orders equal the number sold (10). Stock did not go negative. Other seckill goods were unchanged.

## Why the old table showed ~99.9% errors

`results_optimized.csv` (the run behind the old “optimized” row): 10850 samples, 9 HTTP 200, 10840 HTTP 400, 1 socket exception. Error rate 99.917%, throughput 1088.59/s, mean 173.31 ms. `tokens.csv` in the repo has 9 distinct user ids (user1 is duplicated). JMeter treats every non-2xx as a failure, so repeat purchases and sold-out responses were the error rate.

`results_baseline.csv`: 8283 samples, 10 HTTP 200, 8273 HTTP 400. Error rate 99.879%. That file was not re-run. The synchronous order path is commented out, so this document does not compare architectures.
