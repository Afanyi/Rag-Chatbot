export function format(ts: number): string {
  const d = new Date(ts);

  // Use UTC-based hours/minutes so server and client produce the same string
  const hours = d.getUTCHours().toString().padStart(2, '0');
  const minutes = d.getUTCMinutes().toString().padStart(2, '0');

  return `${hours}:${minutes}`;
}
