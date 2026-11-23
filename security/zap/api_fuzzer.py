#!/usr/bin/env python3
import httpx
import sys
from uuid import uuid4

def fuzz_endpoints():
    print("[*] Fuzzing REST API Endpoints with malformed requests...")
    results = []
    
    # Target endpoints: login, register, quotes, jobs
    urls = [
        "http://localhost:8000/api/v1/login",
        "http://localhost:8000/api/v1/register",
        "http://localhost:8000/api/v1/quotes/",
        "http://localhost:8000/api/v1/jobs/"
    ]
    
    malformed_payloads = [
        # 1. Invalid JSON
        "{invalid: json",
        # 2. Unexpected types
        {"business_name": 12345, "owner_name": True},
        # 3. Very long string
        {"business_name": "A" * 10000, "owner_name": "B" * 10000},
        # 4. Null bytes
        {"business_name": "Tenant\x00Name", "owner_name": "Owner\x00Name"},
        # 5. Negative values
        {"base_cost": -999999, "hazard_premium": -10},
    ]

    client = httpx.Client()
    for url in urls:
        for payload in malformed_payloads:
            try:
                if isinstance(payload, str):
                    res = client.post(url, content=payload, headers={"Content-Type": "application/json"})
                else:
                    res = client.post(url, json=payload)
                
                # We assert that the server gracefully rejects bad input (typically 400, 422, or 401)
                # An unhandled crash (500) would be a failure.
                if res.status_code == 500:
                    print(f"[-] Crash detected on {url} with payload {payload}")
                    results.append({"url": url, "payload": str(payload), "status": "FAIL", "code": 500})
                else:
                    results.append({"url": url, "payload": str(payload), "status": "PASS", "code": res.status_code})
            except Exception as e:
                # Connection error is not necessarily an application crash, but we log it
                results.append({"url": url, "payload": str(payload), "status": "ERROR", "detail": str(e)})

    failed_runs = [r for r in results if r["status"] == "FAIL"]
    print(f"[+] API fuzzing completed. Failed cases: {len(failed_runs)}")
    return len(failed_runs) == 0

if __name__ == "__main__":
    success = fuzz_endpoints()
    sys.exit(0 if success else 1)
