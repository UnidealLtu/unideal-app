import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'https://unideal-prod.group-6-m7011e-ltu.se';

export const options = {
  vus: 1,
  duration: '30s',
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
  },
};

export default function () {
  const home = http.get(`${BASE_URL}/`);
  check(home, { 'home 200': (r) => r.status === 200 });

  const listings = http.get(`${BASE_URL}/api/listings`);
  check(listings, { 'listings 200': (r) => r.status === 200 });

  sleep(1);
}
