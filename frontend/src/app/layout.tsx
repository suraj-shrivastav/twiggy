import localFont from "next/font/local";
import { themeScript } from "@/lib/theme";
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
  metadataBase: new URL("https://twiggy-8ja9.onrender.com"),
  title: "Twiggy Genie",
  description:
    "Order food in your own words, by chat or from your own AI assistant. Simulated delivery.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    // The theme script sets data-theme before React starts.
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className={display.variable + " " + body.variable}>{children}</body>
    </html>
  );
}
