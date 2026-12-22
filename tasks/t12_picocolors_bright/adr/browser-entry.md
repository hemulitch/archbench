# Keep the browser entry independent of the Node runtime

Picocolors supports browser bundles and Node.js. The browser entry provides
plain-text formatters and can run in a bundle without Node built-ins or Node
globals. Node terminal detection belongs in the Node entry.

This decision summarizes the upstream browser mapping in `package.json`,
the separate browser implementation in `picocolors.browser.js`, and the
browser support documented in `README.md`.
