import localFont from "next/font/local";
import "./globals.css";
// Preloaded with the page. The stylesheet reads the two families as --display and --body.
const display = localFont({
  src: "../../node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-600-normal.woff2",
  weight: "600",
  variable: "--display",
  fallback: ["system-ui", "sans-serif"],
});
const body = localFont({
  src: [
    {
      path: "../../node_modules/@fontsource/inter/files/inter-latin-400-normal.woff2",
      weight: "400",
    },
    {
      path: "../../node_modules/@fontsource/inter/files/inter-latin-500-normal.woff2",
      weight: "500",
    },
    {
      path: "../../node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2",
      weight: "600",
    },
    {
      path: "../../node_modules/@fontsource/inter/files/inter-latin-700-normal.woff2",
      weight: "700",
    },
  ],
  variable: "--body",
  fallback: ["system-ui", "sans-serif"],
});
export const metadata = {
  title: "Twiggy Genie",
  description: "Find a meal, build your cart and review a simulated order.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={display.variable + " " + body.variable}>{children}</body>
    </html>
  );
}
