"""Audit public sitemap URLs for common technical SEO signals (Python 3.10+)."""
import argparse
import csv
import gzip
import io
import re
import time
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

MAX_BYTES = 5 * 1024 * 1024
FIELDS = ("url", "status", "final_url", "redirected", "canonical", "noindex", "error")


def fetch(url, timeout):
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are supported")
    req = Request(url, headers={"User-Agent": "SitemapSignalAudit/0.1"})
    try:
        response = urlopen(req, timeout=timeout)
    except HTTPError as error:
        response = error
    with response:
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Response exceeded 5 MiB")
        return response.status, response.geturl(), response.headers, data


def sitemap_urls(start, limit, timeout, delay):
    pending, seen, pages = [start], set(), set()
    while pending and len(pages) < limit:
        source = pending.pop(0)
        if source in seen:
            continue
        if len(seen) >= 100:
            raise ValueError("Sitemap index exceeded 100 files")
        seen.add(source)
        status, final, _, body = fetch(source, timeout)
        if status != 200:
            raise ValueError(f"Sitemap returned HTTP {status}: {source}")
        if body.startswith(b"\x1f\x8b"):
            with gzip.GzipFile(fileobj=io.BytesIO(body)) as compressed:
                body = compressed.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError("Decompressed sitemap exceeded 5 MiB")
        if re.search(br"<!DOCTYPE|<!ENTITY", body, re.I):
            raise ValueError("DTD and entity declarations are not supported")
        root = ET.fromstring(body)
        kind = root.tag.rsplit("}", 1)[-1]
        if kind not in ("sitemapindex", "urlset"):
            raise ValueError(f"Unexpected sitemap root: {kind}")
        for entry in root:
            loc = next((node for node in entry if node.tag.rsplit("}", 1)[-1] == "loc"), None)
            if loc is None or not loc.text:
                continue
            url = urljoin(final, loc.text.strip())
            if urlsplit(url).scheme not in ("http", "https"):
                continue
            if kind == "sitemapindex":
                if url not in seen and url not in pending:
                    pending.append(url)
            elif url not in pages:
                pages.add(url)
                yield url
                if len(pages) >= limit:
                    break
        time.sleep(delay)


class Signals(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = ""
        self.noindex = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.canonical = self.canonical or (attrs.get("href") or "")
        if tag == "meta" and (attrs.get("name") or "").lower() in ("robots", "googlebot"):
            self.noindex |= bool(re.search(r"\bnoindex\b|\bnone\b", attrs.get("content") or "", re.I))


def audit(url, timeout):
    row = dict.fromkeys(FIELDS, "")
    row["url"] = url
    try:
        status, final, headers, data = fetch(url, timeout)
        row.update(status=status, final_url=final, redirected=final != url)
        header = ", ".join(headers.get_all("X-Robots-Tag", []))
        blocked = bool(re.search(r"\bnoindex\b|\bnone\b", header, re.I))
        if headers.get_content_type() in ("text/html", "application/xhtml+xml"):
            parser = Signals()
            parser.feed(data.decode(headers.get_content_charset() or "utf-8", errors="replace"))
            row["canonical"] = urljoin(final, parser.canonical) if parser.canonical else ""
            blocked |= parser.noindex
        row["noindex"] = blocked
    except (OSError, URLError, ValueError, LookupError) as error:
        row["error"] = str(error)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sitemap", help="Public sitemap XML URL")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--delay", type=float, default=0.5, help="Seconds between requests")
    parser.add_argument("--output", default="audit.csv")
    args = parser.parse_args()
    if args.limit < 1 or args.timeout <= 0 or args.delay < 0.1:
        parser.error("Use a positive limit and timeout, and a delay of at least 0.1 seconds")
    try:
        with open(args.output, "w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=FIELDS)
            writer.writeheader()
            for url in sitemap_urls(args.sitemap, args.limit, args.timeout, args.delay):
                row = audit(url, args.timeout)
                writer.writerow(row)
                print(row["status"] or "ERROR", url)
                time.sleep(args.delay)
    except (OSError, ValueError, ET.ParseError) as error:
        parser.exit(1, f"Audit stopped: {error}\n")
    print(f"Report: {args.output}")


if __name__ == "__main__":
    main()
