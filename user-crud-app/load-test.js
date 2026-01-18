import http from "k6/http";
import { check } from "k6";

export const options = {
  scenarios: {
    db_stress: {
      executor: "constant-vus",
      vus: 400,          // increase to 1500–2000 if needed
      duration: "3m",
    },
  },
  thresholds: {
    http_req_failed: ["rate>0.2"],   // expect failures
    http_req_duration: ["p(95)>2000"],
  },
};

const BASE_URL =
  "http://k8s-ingressn-albpubli-852520a822-1644395585.us-east-1.elb.amazonaws.com";

const headers = { "Content-Type": "application/json" };

export default function () {
  const userId = 1; // SAME ID → LOCK CONTENTION

  const payload = JSON.stringify({
    name: "db-stress-test",
    email: `user-${__VU}-${Math.random()}@test.com`,
  });

  const requests = [
    // CREATE (write)
    {
      method: "POST",
      url: `${BASE_URL}/users`,
      body: payload,
      params: { headers },
    },

    // READ (replica / primary)
    {
      method: "GET",
      url: `${BASE_URL}/users`,
    },

    // UPDATE SAME ROW (forces row lock)
    {
      method: "PUT",
      url: `${BASE_URL}/users/${userId}`,
      body: JSON.stringify({ name: "updated-heavy" }),
      params: { headers },
    },

    // UPDATE AGAIN (lock pile-up)
    {
      method: "PUT",
      url: `${BASE_URL}/users/${userId}`,
      body: JSON.stringify({ name: "updated-again" }),
      params: { headers },
    },

    // DELETE SAME ROW (even more contention)
    {
      method: "DELETE",
      url: `${BASE_URL}/users/${userId}`,
    },
  ];

  const responses = http.batch(requests);

  check(responses[0], {
    "create ok": (r) => r.status === 200 || r.status === 201,
  });
}
