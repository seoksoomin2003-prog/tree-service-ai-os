#!/usr/bin/env python3
import os
import re
import sys

# Sensitive patterns (passwords, JWT keys, Stripe secrets, Supabase secrets, Sentry DSNs, Resend APIs)
PATTERNS = {
    "Stripe Secret": r"sk_live_[0-9a-zA-Z]{24,}",
    "Stripe Test Key": r"sk_test_[0-9a-zA-Z]{24,}",
    "Stripe Webhook Secret": r"whsec_[0-9a-zA-Z]{32,}",
    "Supabase Key": r"sb_[0-9a-zA-Z]{40,}",
    "Resend API Key": r"re_[0-9a-zA-Z]{24,}",
    "AWS Access Key": r"AKIA[0-9A-Z]{16}",
    "AWS Secret Key": r"aws_secret_access_key\s*=\s*[0-9a-zA-Z/+=]{40}",
    "Generic Private Key": r"-----BEGIN PRIVATE KEY-----",
}

def scan_secrets(root_dir):
    print("[*] Scanning repository files for hardcoded secrets...")
    violations = []
    
    # Files to exclude from scan
    exclude_dirs = {".git", ".next", "node_modules", ".pytest_cache", "__pycache__", ".pnpm-store"}
    exclude_files = {"secret_scanner.py", "zap_report.json"}

    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        for file in files:
            if file in exclude_files:
                continue
                
            path = os.path.join(root, file)
            # Skip binary files
            if file.endswith((".png", ".jpg", ".jpeg", ".webp", ".ico", ".pdf", ".pyc", ".db")):
                continue
                
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                    
                for name, pattern in PATTERNS.items():
                    matches = re.findall(pattern, content)
                    if matches:
                        for match in matches:
                            # Verify if it's not a placeholder
                            if "placeholder" not in match.lower() and "change" not in match.lower():
                                violations.append({
                                    "file": path,
                                    "secret_type": name,
                                    "snippet": match[:10] + "..."
                                })
            except Exception as e:
                pass
                
    print(f"[+] Secret scanning completed. Hardcoded violations detected: {len(violations)}")
    for v in violations:
         print(f"    - Violation: {v['secret_type']} in {v['file']}")
    return len(violations) == 0

if __name__ == "__main__":
    workspace = "/Users/soominseok/Desktop/Tree Service AI OS"
    success = scan_secrets(workspace)
    sys.exit(0 if success else 1)
