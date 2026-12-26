import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

/** @type {import("stylelint").Config} */
export default {
  extends: [resolve("stylelint-config-standard-scss")],
  rules: {
    "no-descending-specificity": null,
    // this fixer is incompatible with the copyright headers
    "comment-whitespace-inside": null,
    // these fixers assume use of `autoprefixer`
    "property-no-vendor-prefix": null,
    "selector-no-vendor-prefix": null,
    "value-no-vendor-prefix": null,
    // these fixers don't work well with variables
    "alpha-value-notation": null,
    "color-function-notation": null,
    // rejects rgba
    "color-function-alias-notation": null,
    // enforce #ffffff instead of #fff
    "color-hex-length": null,
    // disable enforce kebab case
    "selector-class-pattern": null,
  },
};

/**
 * Resolve packages from NODE_PATH for pre-commit/prek, with a fallback for
 * ESM-only packages that reject require.resolve(). The fallback isn't
 * exhaustive, but covers most cases in practice.
 */
function resolve(name) {
  const require = createRequire(import.meta.url);
  try {
    return require.resolve(name);
  } catch {
    for (const dir of require.resolve.paths(name) ?? []) {
      const pkgPath = path.join(dir, name, "package.json");
      if (!fs.existsSync(pkgPath)) continue;
      const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf8"));
      const main = pkg.exports?.["."] ?? pkg.exports;
      const entry =
        (typeof main === "string"
          ? main
          : (main?.import ?? main?.default ?? main?.require)) ??
        pkg.main ??
        "index.js";
      return path.join(dir, name, entry);
    }
    return name;
  }
}
