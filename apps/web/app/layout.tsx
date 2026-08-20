import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AgentCart — AI Commerce Gateway",
  description: "Make your Razorpay store buyable by autonomous AI agents.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
