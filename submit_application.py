#!/usr/bin/env python3
"""
Script to submit application to B12 via POST request with HMAC-SHA256 signature.
Designed to run in GitHub Actions or other CI environments.
"""

import json
import os
import sys
import hmac
import hashlib
from datetime import datetime, timezone
import requests


def generate_timestamp():
    """Generate ISO 8601 timestamp in UTC."""
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def create_canonical_payload(data):
    """
    Create canonical JSON payload:
    - Keys sorted alphabetically
    - No extra whitespace (compact)
    - UTF-8 encoded
    """
    # Sort keys alphabetically
    sorted_data = dict(sorted(data.items()))
    # Create compact JSON (no whitespace)
    return json.dumps(sorted_data, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def generate_signature(payload_bytes, secret):
    """Generate HMAC-SHA256 signature for the payload."""
    signature = hmac.new(
        secret.encode('utf-8'),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()
    return f"sha256={signature}"


def get_github_context():
    """Extract GitHub Actions context from environment variables."""
    repository = os.environ.get('GITHUB_REPOSITORY', '')
    run_id = os.environ.get('GITHUB_RUN_ID', '')
    server_url = os.environ.get('GITHUB_SERVER_URL', 'https://github.com')
    
    repository_link = f"{server_url}/{repository}" if repository else ""
    action_run_link = f"{server_url}/{repository}/actions/runs/{run_id}" if repository and run_id else ""
    
    return repository_link, action_run_link


def main():
    """Main function to submit application."""
    # Get required fields from environment variables
    name = os.environ.get('APPLICATION_NAME', '')
    email = os.environ.get('APPLICATION_EMAIL', '')
    resume_link = os.environ.get('APPLICATION_RESUME_LINK', '')
    
    # Get GitHub context (works for GitHub Actions)
    repository_link, action_run_link = get_github_context()
    
    # Validate required fields
    required_fields = {
        'name': name,
        'email': email,
        'resume_link': resume_link,
        'repository_link': repository_link,
        'action_run_link': action_run_link
    }
    
    missing_fields = [key for key, value in required_fields.items() if not value]
    if missing_fields:
        print(f"Error: Missing required environment variables: {', '.join(missing_fields)}", file=sys.stderr)
        sys.exit(1)
    
    # Create payload
    payload_data = {
        'action_run_link': action_run_link,
        'email': email,
        'name': name,
        'repository_link': repository_link,
        'resume_link': resume_link,
        'timestamp': generate_timestamp()
    }
    
    # Create canonical JSON payload
    payload_bytes = create_canonical_payload(payload_data)
    
    # Generate signature
    signing_secret = 'hello-there-from-b12'
    signature = generate_signature(payload_bytes, signing_secret)
    
    # Prepare request
    url = 'https://b12.io/apply/submission'
    headers = {
        'Content-Type': 'application/json',
        'X-Signature-256': signature
    }
    
    # Send POST request
    try:
        response = requests.post(url, data=payload_bytes, headers=headers)
        response.raise_for_status()
        
        # Parse response
        result = response.json()
        if result.get('success'):
            receipt = result.get('receipt', '')
            print(f"Submission successful! Receipt: {receipt}")
            return receipt
        else:
            print(f"Error: Submission failed. Response: {result}", file=sys.stderr)
            sys.exit(1)
            
    except requests.exceptions.RequestException as e:
        print(f"Error: Failed to submit application: {e}", file=sys.stderr)
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response status: {e.response.status_code}", file=sys.stderr)
            print(f"Response body: {e.response.text}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

