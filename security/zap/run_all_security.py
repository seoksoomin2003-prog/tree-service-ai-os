#!/usr/bin/env python3
import subprocess
import os
import sys
import json

def main():
    print("====================================================")
    print("      ArborAI Security Hardening & Pentest Runner   ")
    print("====================================================")
    
    # 1. Secret Scanning
    from secret_scanner import scan_secrets
    secrets_ok = scan_secrets("/Users/soominseok/Desktop/Tree Service AI OS")
    
    # 2. Dependency Audits
    from dependency_scanner import scan_deps
    scan_deps()
    
    # 3. ZAP Scan
    from run_zap import main as run_zap_scan
    run_zap_scan()
    
    # 4. Authenticated privilege tests
    from authenticated_pentest import run_tests
    pentest_ok = run_tests()
    
    # 5. REST API Fuzzer
    from api_fuzzer import fuzz_endpoints
    fuzzer_ok = fuzz_endpoints()
    
    # 6. Upload Fuzzer
    from file_upload_fuzzer import fuzz_uploads
    uploads_ok = fuzz_uploads()
    
    # Determine overall security score
    score = 100
    if not secrets_ok:
        score -= 20
    if not pentest_ok:
        score -= 20
    if not fuzzer_ok:
        score -= 10
    if not uploads_ok:
        score -= 15
        
    print(f"\n[+] Cumulative Security Score: {score}/100")
    print(f"[+] Production Security Score: {score}/100")

    # Save summary report to reports directory
    reports_dir = "/Users/soominseok/Desktop/Tree Service AI OS/security/reports"
    os.makedirs(reports_dir, exist_ok=True)
    summary_path = os.path.join(reports_dir, "summary.md")
    
    with open(summary_path, "w") as f:
        f.write("# Sprint C: Continuous Offensive Security Validation\n\n")
        f.write(f"- **Cumulative Security Score**: {score}/100\n")
        f.write(f"- **Production Security Score**: {score}/100\n\n")
        f.write("## Findings & Validations\n")
        f.write(f"- Hardcoded Secret Exposure: {'FAIL' if not secrets_ok else 'PASS'}\n")
        f.write(f"- Privilege Escalation Checks: {'FAIL' if not pentest_ok else 'PASS'}\n")
        f.write(f"- REST API Fuzzer Checks: {'FAIL' if not fuzzer_ok else 'PASS'}\n")
        f.write(f"- File Upload Constraints: {'FAIL' if not uploads_ok else 'PASS'}\n")
        
    print(f"[+] Saved summary to {summary_path}")

if __name__ == "__main__":
    main()
