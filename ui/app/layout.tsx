import type { Metadata } from "next";
import "./globals.css";
import { Geist } from "next/font/google";
import { cn } from "@/lib/utils";
import { AppShell } from "@/components/app-shell";

const geist = Geist({subsets:['latin'],variable:'--font-sans'});

export const metadata: Metadata = {
  title: "Manus",
  description: "manus是一个行动引擎，它超越了答案的范畴，可以执行任务，自动化脚本，和调用工具",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="zh-CN" className={cn("font-sans", geist.variable)}
    >
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
