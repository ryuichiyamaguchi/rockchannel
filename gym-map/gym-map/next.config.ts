import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "export", // static export to out/
  trailingSlash: true, // emit directory index.html for static hosting
  images: { unoptimized: true }, // required for next/image under static export
};

export default nextConfig;
