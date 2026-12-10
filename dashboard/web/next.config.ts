import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  devIndicators: false, // tombol dev-tools 32 px mengganggu cek target sentuh 44 px di e2e
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
