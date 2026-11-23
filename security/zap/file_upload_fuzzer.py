#!/usr/bin/env python3
import httpx
import sys
from io import BytesIO

def fuzz_uploads():
    print("[*] Fuzzing File Upload endpoint with malicious payloads...")
    results = []
    
    url = "http://localhost:8000/api/v1/storage/upload"
    
    # Malicious test payloads
    payloads = [
        # 1. Executable file
        ("shell.sh", b"#!/bin/bash\necho Malicious", "text/x-shellscript"),
        # 2. SVG containing JavaScript
        ("vector.svg", b'<svg><script>alert("XSS")</script></svg>', "image/svg+xml"),
        # 3. Spoofed extension with matching mime
        ("spoofed.jpg", b"<?php phpinfo(); ?>", "image/jpeg"),
        # 4. Double extensions
        ("avatar.png.php", b"malicious web shell", "application/x-httpd-php"),
    ]
    
    client = httpx.Client()
    for filename, content, mime in payloads:
        try:
            files = {"file": (filename, BytesIO(content), mime)}
            res = client.post(url, files=files)
            
            # Since the backend implements file sniffing (magic numbers, EICAR check, sizes),
            # these uploads should be rejected (400, 422, or 403 status code).
            # If any of these bypass filters and upload successfully (200/201), it's a vulnerability.
            if res.status_code in {200, 201}:
                print(f"[-] Vulnerability: Upload bypass for {filename}")
                results.append({"filename": filename, "status": "FAIL", "code": res.status_code})
            else:
                results.append({"filename": filename, "status": "PASS", "code": res.status_code})
        except Exception as e:
            results.append({"filename": filename, "status": "ERROR", "detail": str(e)})
            
    failures = [r for r in results if r["status"] == "FAIL"]
    print(f"[+] File upload fuzzing completed. Failed cases: {len(failures)}")
    return len(failures) == 0

if __name__ == "__main__":
    success = fuzz_uploads()
    sys.exit(0 if success else 1)
