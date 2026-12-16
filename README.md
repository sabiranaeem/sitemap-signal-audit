# Sitemap Signal Audit

A small, dependency-free Python command-line utility for web developers and technical SEO practitioners. It turns a website's sitemap into an actionable CSV report so you can investigate indexing issues without manually opening every URL.

## Features

- Reads XML sitemaps, nested sitemap indexes, and gzip-compressed sitemaps.
- Deduplicates URLs and records HTTP status codes and final destination URLs.
- Detects HTML canonical tags, robots meta tags, and X-Robots-Tag noindex signals.
- Exports results to CSV for filtering or importing into spreadsheets.
- Includes configurable request delays, timeouts, and URL limits.

## Getting started

Requires Python 3.10 or newer. No external packages are needed.

```bash
git clone https://github.com/sabiranaeem/sitemap-signal-audit.git
cd sitemap-signal-audit
python sitemap_audit.py https://example.com/sitemap.xml --limit 50 --delay 1 --output audit.csv
```

Replace the example URL with a site you own or have permission to audit. Use `python sitemap_audit.py --help` to see all options.

## Report columns

| Column | Meaning |
| --- | --- |
| url | URL found in the sitemap |
| status | Final HTTP response status |
| final_url | URL after redirects |
| redirected | Whether the final URL differs |
| canonical | Canonical URL declared in HTML, if found |
| noindex | Whether a noindex or none signal was detected |
| error | Fetching or parsing error, if any |

## Limitations

This is an early-stage utility, not a Google Search Console replacement. It does not verify actual Google index coverage, JavaScript-rendered metadata, robots.txt access, or Google's selected canonical. Header directives scoped to other crawlers can also be flagged. Large responses are capped at 5 MiB. Only run it on trusted public sitemaps with appropriate permission and conservative rate limits.

## Roadmap

- Automated tests and fixture-based validation.
- More precise crawler-specific directive parsing.
- robots.txt checks and improved redirect diagnostics.
- Better summary reporting and continuous integration.

## Contributing

Bug reports, documentation improvements, and pull requests are welcome. Please provide reproducible examples without private URLs, credentials, or customer data.

## License

MIT. See [LICENSE](LICENSE).
