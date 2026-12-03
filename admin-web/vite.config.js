import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  define: {
    "import.meta.env.VITE_PORTAL": JSON.stringify(mode === "superadmin" ? "superadmin" : "organization"),
  },
  server: {
    port: 5173,
    strictPort: true,
  },
}));
