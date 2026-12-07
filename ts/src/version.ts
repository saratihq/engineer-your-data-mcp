import { createRequire } from "node:module";

/** The package version, read from package.json next to `dist/`. */
export const VERSION: string = (createRequire(import.meta.url)("../package.json") as { version: string }).version;

/**
 * How hints write a command for the user to run next. A bare `trackcheck` exists only once the package is
 * installed, and `npx trackcheck` would fetch whatever package takes the unscoped name.
 */
export const RUN = "npx @sarati/trackcheck";

/** An argument as a POSIX shell reads it back, so a printed command can be pasted as it is. */
export function shellQuote(arg: string): string {
  return /^[\w@%+=:,./-]+$/.test(arg) ? arg : `'${arg.replaceAll("'", `'\\''`)}'`;
}
