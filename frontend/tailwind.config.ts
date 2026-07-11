import type { Config } from "tailwindcss";
export default { content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"], theme: { extend: { colors: { ink: "#17211c", paper: "#f5f3eb", sage: "#5e7967", lime: "#cbe86b" } } }, plugins: [] } satisfies Config;
