# Performance Analysis (REQ17) – UniDeal

This document describes the load tests performed on UniDeal and presents the results. It also identifies the bottlenecks found in the system.

## How we tested

We load tested the system with [Locust](https://locust.io/) (see `locustfile.py`). The test ran against production on 17 December 2026 for about 9 minutes with 500 concurrent users, spawned at a rate of about 10 new users per second.

Each simulated user performed the following, with a random pause of 0.1–2 seconds between requests:

| Share | Request                  | Description           |
|-------|--------------------------|-----------------------|
| 50 %  | `GET /api/listings`      | List all listings     |
| 30 %  | `GET /api/listings/{id}` | View a single listing |
| 20 %  | `GET /`                  | Start page            |

The full Locust report is available in [`results/locust-report-2026-12-17.html`](results/locust-report-2026-12-17.html).

## Results

|                 | Start page `/` | `/api/listings` | `/api/listings/[id]` | Total       |
|-----------------|----------------|-----------------|----------------------|-------------|
| Requests        | 23,525         | 59,024          | 35,413               | 117,962     |
| Failures        | 0              | 329             | 217                  | 546 (0.5 %) |
| Median          | 37 ms          | 49 ms           | 49 ms                | 47 ms       |
| 95th percentile | 520 ms         | 720 ms          | 720 ms               | 680 ms      |

- The system handled at most about **450 requests per second**.
- At about **400 requests per second**, response times started to rise sharply. The system stopped responding twice during the test, at 10:45 and 10:51 (CET).
- All failures were `500 Internal Server Error` responses from the listings service.

![Locust charts](results/locust-charts.png)

## Identified bottleneck

**The listings service is the bottleneck.** All failures came from the listings service's endpoints (`/api/listings` and `/api/listings/[id]`), while the start page returned no errors at all. One of the listings service's three pods crashed during the test. While it was restarting, the remaining pods had to handle the full load, which led to long response times and errors.

## Suggested improvements

- Give the listings service more memory/CPU or more replicas, or use autoscaling (HPA).
- Add pagination to `/api/listings`, so that not all listings are fetched in every request.