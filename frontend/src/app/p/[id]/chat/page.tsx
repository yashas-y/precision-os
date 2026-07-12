"use client";

import { ChatPanel } from "@/components/chat";

export default function ChatPage({ params }: { params: { id: string } }) {
  return (
    <div>
      <header className="mb-4">
        <h1 className="text-2xl font-bold tracking-tight">AI Chat</h1>
        <p className="mt-1 text-sm text-ink-muted">
          Every answer is grounded in this patient&apos;s records and cited sources.
        </p>
      </header>
      <ChatPanel patientId={params.id} />
    </div>
  );
}
