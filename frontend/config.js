// config.js
// ---------
// Central configuration for the frontend.
// Change API_BASE_URL to point to a remote server when deploying.

const CONFIG = {
  // In production on EC2 or EKS, replace with the server's public IP or domain.
  // e.g. "http://ec2-xx-xx-xx-xx.compute-1.amazonaws.com:8000"
  //      "http://your-load-balancer-dns.us-east-1.elb.amazonaws.com"
  API_BASE_URL: "",   // empty = same origin (works for Docker & direct uvicorn)

  // Endpoints
  ENDPOINTS: {
    students: "/api/students",
    student: (id) => `/api/students/${id}`,
    upload: (id) => `/api/students/${id}/upload`,
    documentUrl: (id) => `/api/students/${id}/document-url`,
    health: "/health",
  },
};
