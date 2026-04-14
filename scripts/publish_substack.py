#!/usr/bin/env python3
"""
publish_substack.py — Publish a diary entry to Substack using Playwright.

No Substack API required — uses browser automation to log in and publish.

Usage:
    python3 publish_substack.py --entry diary-entry-001.md
    python3 publish_substack.py --entry diary-entry-001.md --draft  # Save as draft

Requirements:
    pip3 install playwright
    python3 -m playwright install chromium
    SUBSTACK_EMAIL, SUBSTACK_PASSWORD, SUBSTACK_URL in environment or .env
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

# Load .env if present
env_path = Path(".env")
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

EMAIL = os.environ.get("SUBSTACK_EMAIL", "")
PASSWORD = os.environ.get("SUBSTACK_PASSWORD", "")
SUBSTACK_URL = os.environ.get("SUBSTACK_URL", "").rstrip("/")

PUBLISH_TIMEOUT = 30_000  # ms


def parse_entry(entry_path: Path) -> dict:
    """Parse diary entry into title + body."""
    text = entry_path.read_text(encoding="utf-8")

    # Extract title from first heading
    title_match = re.search(r"^#{1,2}\s+(.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else entry_path.stem

    # Remove the heading from body
    body = re.sub(r"^#{1,2}.*$", "", text, flags=re.MULTILINE, count=1).strip()

    return {"title": title, "body": body, "raw": text}


def publish(entry: dict, draft: bool = False) -> str:
    """Publish entry to Substack. Returns published URL."""
    try:
        from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    except ImportError:
        print("Playwright not installed. Run: pip3 install playwright && python3 -m playwright install chromium")
        sys.exit(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        try:
            # 1. Log in
            print("Logging into Substack...")
            page.goto(f"{SUBSTACK_URL}/sign-in", timeout=PUBLISH_TIMEOUT)
            page.wait_for_timeout(2000)

            # Enter email
            email_input = page.locator("input[type='email'], input[name='email']").first
            email_input.fill(EMAIL)

            # Click continue / submit
            page.keyboard.press("Enter")
            page.wait_for_timeout(2000)

            # Enter password if prompted
            try:
                pwd_input = page.locator("input[type='password']").first
                pwd_input.wait_for(timeout=5000)
                pwd_input.fill(PASSWORD)
                page.keyboard.press("Enter")
                page.wait_for_timeout(3000)
            except PlaywrightTimeout:
                pass  # Magic link or other auth flow

            # 2. Navigate to new post
            print("Opening new post editor...")
            page.goto(f"{SUBSTACK_URL}/publish/post", timeout=PUBLISH_TIMEOUT)
            page.wait_for_timeout(3000)

            # 3. Set title
            print(f"Setting title: {entry['title'][:50]}...")
            title_input = page.locator("[data-testid='post-title-input'], .post-title, h1[contenteditable]").first
            title_input.click()
            title_input.fill(entry["title"])
            page.wait_for_timeout(500)

            # 4. Set body
            print("Setting body content...")
            body_area = page.locator(".editor-content, [data-testid='editor-body'], div[contenteditable='true']").nth(1)
            body_area.click()
            body_area.fill(entry["body"])
            page.wait_for_timeout(1000)

            # 5. Publish or save as draft
            if draft:
                print("Saving as draft...")
                save_btn = page.locator("button:has-text('Save'), button:has-text('Draft')").first
                save_btn.click()
                page.wait_for_timeout(2000)
                current_url = page.url
                print(f"✓ Saved as draft: {current_url}")
                return current_url
            else:
                print("Publishing...")
                publish_btn = page.locator("button:has-text('Publish'), button:has-text('Continue')").first
                publish_btn.click()
                page.wait_for_timeout(3000)

                # Confirm publish in dialog if needed
                try:
                    confirm_btn = page.locator("button:has-text('Publish now'), button:has-text('Send')").first
                    confirm_btn.wait_for(timeout=5000)
                    confirm_btn.click()
                    page.wait_for_timeout(5000)
                except PlaywrightTimeout:
                    pass

                current_url = page.url
                print(f"✓ Published: {current_url}")
                return current_url

        except Exception as e:
            print(f"Error during publishing: {e}", file=sys.stderr)
            page.screenshot(path="publish-error.png")
            print("Screenshot saved to publish-error.png for debugging")
            raise
        finally:
            browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish diary entry to Substack")
    parser.add_argument("--entry", required=True, help="Path to diary entry markdown file")
    parser.add_argument("--draft", action="store_true", help="Save as draft instead of publishing")
    args = parser.parse_args()

    if not EMAIL or not PASSWORD:
        print("SUBSTACK_EMAIL and SUBSTACK_PASSWORD must be set in .env or environment", file=sys.stderr)
        sys.exit(1)

    if not SUBSTACK_URL:
        print("SUBSTACK_URL must be set (e.g. https://yourpub.substack.com)", file=sys.stderr)
        sys.exit(1)

    entry_path = Path(args.entry)
    if not entry_path.exists():
        print(f"Entry file not found: {entry_path}", file=sys.stderr)
        sys.exit(1)

    entry = parse_entry(entry_path)
    print(f"Publishing: {entry['title']}")
    url = publish(entry, draft=args.draft)
    print(f"\nDone. URL: {url}")


if __name__ == "__main__":
    main()
