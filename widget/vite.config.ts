import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The page and the chat service look like one site to the browser.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/chat": "http://127.0.0.1:8000",
      "/verify": "http://127.0.0.1:8000",
    },
  },
});
