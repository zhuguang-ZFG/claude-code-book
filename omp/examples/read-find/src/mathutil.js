export function clamp(value, lower, upper) {
  return Math.min(upper, Math.max(lower, value));
}
