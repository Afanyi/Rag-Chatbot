'use client';

import MessageBubble from './MessageBubble';
import type { Message } from '../../lib/types';
import { useEffect, useRef } from 'react';

export default function ChatWindow({ messages, pending }: { messages: Message[]; pending: boolean }) {
  const endRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => endRef.current?.scrollIntoView({ behavior: 'smooth' }), [messages, pending]);

  return (
    <div className="window">
      {messages.map(m => (
        <MessageBubble key={m.id} message={m} />
      ))}
      {pending && (
        <div className="row left">
          <div className="bubble theirs">
            <div className="typing-indicator">
              <span>Bot schreibt</span>
              <div className="typing-dots">
                <div className="typing-dot"></div>
                <div className="typing-dot"></div>
                <div className="typing-dot"></div>
              </div>
            </div>
          </div>
        </div>
      )}
      <div ref={endRef} />
    </div>
  );
}
