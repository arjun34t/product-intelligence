import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import { tanstackStart } from "@tanstack/react-start/plugin/vite";
import viteReact from "@vitejs/plugin-react";
import { nitro } from "nitro/vite";
import { defineConfig } from "vite";

export default defineConfig({
  server: {
    host: true,
    port: 8080,
    strictPort: true,
  },
  resolve: {
    // Vite 8 reads compilerOptions.paths natively ("@/*" -> "./src/*"), which
    // replaces the vite-tsconfig-paths plugin.
    tsconfigPaths: true,
    // Belt and braces: ~100 modules import through "@/", and the explicit alias
    // keeps them resolving through the SSR/nitro re-bundle path regardless.
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
    // React and the TanStack router/query stores are module-level singletons. A
    // second copy pulled into the SSR graph surfaces as "Invalid hook call" or a
    // silently-undefined router context, so pin them to one instance each.
    dedupe: [
      "react",
      "react-dom",
      "react/jsx-runtime",
      "react/jsx-dev-runtime",
      "@tanstack/react-router",
      "@tanstack/router-core",
      "@tanstack/react-query",
      "@tanstack/query-core",
    ],
  },
  plugins: [
    tailwindcss(),
    tanstackStart({
      srcDirectory: "src",
      // Points the SSR build at src/server.ts, our h3 error-normalising wrapper.
      // Resolved relative to srcDirectory. This is also the built-in default,
      // kept explicit because the wrapper is load-bearing.
      server: { entry: "server" },
      // Fail the build if server-only code reaches the client bundle.
      importProtection: {
        behavior: "error",
        client: { files: ["**/server/**"], specifiers: ["server-only"] },
      },
    }),
    // Must come after tanstackStart() — it is not bundled into it.
    viteReact(),
    // Builds the deployable server into .output/. Defaults to the node-server
    // preset, replacing the Cloudflare target the previous vendor config forced.
    nitro(),
  ],
});

// Note: do NOT add tanstackRouter() from @tanstack/router-plugin here.
// tanstackStart runs route generation internally; adding it again
// double-generates routeTree.gen.ts.
