'use client';

import { useCallback } from 'react';
import ChatWindow from './components/ChatWindow';
import Composer from './components/Composer';
import { useChatState } from './hooks/useChatState';

export default function ChatPage() {
  const { messages, send, pending, connected } = useChatState();

  const handleSend = useCallback(
    (text: string) => {
      if (typeof send === 'function') {
        send(text);
      } else {
        // Failsafe: avoid crashing the UI
        // You can also show a toast here if you want
        console.error('send is not a function at runtime:', send);
      }
    },
    [send],
  );

  return (
    <main className="container">
      <section className="card">
        <div className="header">
          <h1>Chat</h1>
          <small>Backend: {connected ? 'reachable' : 'not reachable'}</small>
        </div>
        <ChatWindow messages={messages} />
        <Composer onSend={handleSend} disabled={pending} />
      </section>
    </main>
  );
}
