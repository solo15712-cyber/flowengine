import type { Metadata } from 'next';
import { Space_Grotesk, JetBrains_Mono } from 'next/font/google';
import './globals.css';

const space = Space_Grotesk({ subsets: ['latin'], variable: '--font-sans', display: 'swap' });
const mono = JetBrains_Mono({ subsets: ['latin'], variable: '--font-mono', display: 'swap' });

export const metadata: Metadata = {
  title: 'FlowEngine — Industrial DAG & AI Workflow Orchestrator',
  description: 'Precision Node-Based Workflow Engine with FastAPI Async DAG & Real-Time SSE Streaming',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`dark ${space.variable} ${mono.variable}`}>
      <body className="min-h-screen font-sans antialiased selection:bg-[#ff5a1f]/30 selection:text-white">
        {children}
      </body>
    </html>
  );
}
