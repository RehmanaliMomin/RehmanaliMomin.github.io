/**
 * Format a date consistently in UTC so date-only frontmatter strings
 * never shift across build-machine timezones.
 */
export function formatDate(
  d: string | Date,
  options: Intl.DateTimeFormatOptions = { year: "numeric", month: "long" },
): string {
  return new Date(d).toLocaleDateString("en-US", {
    timeZone: "UTC",
    ...options,
  });
}

/**
 * Estimate reading time in minutes from raw markdown/mdx body text.
 */
export function readingTime(body: string | undefined): number {
  if (!body) return 1;
  const words = body
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/[#>*_`[\]()!-]/g, " ")
    .trim()
    .split(/\s+/)
    .filter(Boolean).length;
  return Math.max(1, Math.round(words / 220));
}
